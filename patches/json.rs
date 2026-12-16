//! JSON builtins (step 26) — optimized zero-alloc array/object/int/string encoding.

use std::rc::Rc;

use php_runtime::Ctx;
use php_types::dtoa::double_to_shortest;
use php_types::{Key, Object, PhpArray, PhpError, PhpStr, PropVis, Zval};

const UNESCAPED_SLASHES: i64 = 64;
const PRETTY_PRINT: i64 = 128;
const UNESCAPED_UNICODE: i64 = 256;
const UNESCAPED_LINE_TERMINATORS: i64 = 2048;
const PARTIAL: i64 = 512;

const INDENT: &[u8] = b"    ";

pub fn json_encode(args: &[Zval], _ctx: &mut Ctx) -> Result<Zval, PhpError> {
    let Some(value) = args.first() else {
        return Err(PhpError::ArgumentCountError(
            "json_encode() expects at least 1 argument, 0 given".to_string(),
        ));
    };
    let flags = args.get(1).map(as_i64).unwrap_or(0);
    let mut out = Vec::with_capacity(256);
    let mut seen = Vec::new();
    match encode(value, flags, 1, &mut seen, &mut out) {
        Ok(()) => Ok(Zval::Str(PhpStr::new(out))),
        Err(()) => Ok(Zval::Bool(false)),
    }
}

#[inline]
fn as_i64(v: &Zval) -> i64 {
    match v {
        Zval::Long(n) => *n,
        Zval::Bool(b) => *b as i64,
        Zval::Double(d) => *d as i64,
        _ => 0,
    }
}

#[inline]
fn partial_null(out: &mut Vec<u8>) {
    out.extend_from_slice(b"null");
}

#[inline]
fn write_i64(n: i64, out: &mut Vec<u8>) {
    let mut buf = [0u8; 20];
    let mut idx = buf.len();
    let neg = n < 0;
    let mut v = n.unsigned_abs();
    loop {
        idx -= 1;
        buf[idx] = b'0' + (v % 10) as u8;
        v /= 10;
        if v == 0 {
            break;
        }
    }
    if neg {
        idx -= 1;
        buf[idx] = b'-';
    }
    out.extend_from_slice(&buf[idx..]);
}

#[inline]
fn write_indent(depth: usize, out: &mut Vec<u8>) {
    out.push(b'\n');
    for _ in 0..depth {
        out.extend_from_slice(INDENT);
    }
}

fn encode(
    v: &Zval,
    flags: i64,
    depth: usize,
    seen: &mut Vec<usize>,
    out: &mut Vec<u8>,
) -> Result<(), ()> {
    let partial = flags & PARTIAL != 0;
    if depth > 512 {
        if partial {
            partial_null(out);
            return Ok(());
        }
        return Err(());
    }
    match v {
        Zval::Null | Zval::Undef => out.extend_from_slice(b"null"),
        Zval::Bool(true) => out.extend_from_slice(b"true"),
        Zval::Bool(false) => out.extend_from_slice(b"false"),
        Zval::Long(n) => write_i64(*n, out),
        Zval::Double(d) => {
            if !d.is_finite() {
                if partial {
                    out.push(b'0');
                    return Ok(());
                }
                return Err(());
            }
            let mut s = double_to_shortest(*d);
            for b in s.iter_mut() {
                if *b == b'E' {
                    *b = b'e';
                }
            }
            out.extend_from_slice(&s);
            if flags & 1024 != 0 && !s.contains(&b'.') && !s.contains(&b'e') {
                out.extend_from_slice(b".0");
            }
        }
        Zval::Str(s) => {
            const NUMERIC_CHECK: i64 = 32;
            if flags & NUMERIC_CHECK != 0 {
                if let Some(info) = php_types::numstr::parse_numeric_ex(s.as_bytes(), true) {
                    if !info.trailing {
                        match info.num {
                            php_types::numstr::Num::Long(n) => {
                                write_i64(n, out);
                                return Ok(());
                            }
                            php_types::numstr::Num::Double(d) if d.is_finite() => {
                                let mut buf = double_to_shortest(d);
                                for b in buf.iter_mut() {
                                    if *b == b'E' {
                                        *b = b'e';
                                    }
                                }
                                out.extend_from_slice(&buf);
                                return Ok(());
                            }
                            _ => {}
                        }
                    }
                }
            }
            let before = out.len();
            if encode_string(s.as_bytes(), flags, out).is_err() {
                if partial {
                    out.truncate(before);
                    partial_null(out);
                    return Ok(());
                }
                return Err(());
            }
        }
        Zval::Array(a) => {
            let addr = Rc::as_ptr(a) as usize;
            if seen.contains(&addr) {
                if partial {
                    partial_null(out);
                    return Ok(());
                }
                return Err(());
            }
            seen.push(addr);
            let r = encode_array(a, flags, depth, seen, out);
            seen.pop();
            r?
        }
        Zval::Object(o) => {
            let addr = Rc::as_ptr(o) as usize;
            if seen.contains(&addr) {
                if partial {
                    partial_null(out);
                    return Ok(());
                }
                return Err(());
            }
            seen.push(addr);
            let r = encode_object(&o.borrow(), flags, depth, seen, out);
            seen.pop();
            r?
        }
        Zval::Ref(r) => encode(&r.borrow(), flags, depth, seen, out)?,
        _ => {
            if partial {
                partial_null(out);
                return Ok(());
            }
            return Err(());
        }
    }
    Ok(())
}

#[inline]
fn is_list(a: &PhpArray) -> bool {
    a.iter()
        .enumerate()
        .all(|(i, (k, _))| matches!(k, Key::Int(n) if n == i as i64))
}

fn encode_array(
    a: &PhpArray,
    flags: i64,
    depth: usize,
    seen: &mut Vec<usize>,
    out: &mut Vec<u8>,
) -> Result<(), ()> {
    const FORCE_OBJECT: i64 = 16;
    if a.is_empty() {
        out.extend_from_slice(if flags & FORCE_OBJECT != 0 { b"{}" } else { b"[]" });
        return Ok(());
    }
    let pretty = flags & PRETTY_PRINT != 0;
    if flags & FORCE_OBJECT == 0 && is_list(a) {
        out.push(b'[');
        for (i, (_, v)) in a.iter().enumerate() {
            if i > 0 {
                out.push(b',');
            }
            if pretty {
                write_indent(depth, out);
            }
            encode(v, flags, depth + 1, seen, out)?;
        }
        if pretty {
            write_indent(depth - 1, out);
        }
        out.push(b']');
    } else {
        out.push(b'{');
        for (i, (k, v)) in a.iter().enumerate() {
            if i > 0 {
                out.push(b',');
            }
            if pretty {
                write_indent(depth, out);
            }
            match k {
                Key::Int(n) => {
                    out.push(b'"');
                    write_i64(n, out);
                    out.push(b'"');
                }
                Key::Str(s) => {
                    encode_string(s.as_bytes(), flags, out)?;
                }
            }
            out.extend_from_slice(if pretty { b": " } else { b":" });
            encode(v, flags, depth + 1, seen, out)?;
        }
        if pretty {
            write_indent(depth - 1, out);
        }
        out.push(b'}');
    }
    Ok(())
}

fn encode_object(
    o: &Object,
    flags: i64,
    depth: usize,
    seen: &mut Vec<usize>,
    out: &mut Vec<u8>,
) -> Result<(), ()> {
    let pretty = flags & PRETTY_PRINT != 0;
    let mut first = true;
    out.push(b'{');
    for (key, v) in o.props.iter() {
        let (disp, vis) = php_types::unmangle_prop_key(key, &o.info);
        if !matches!(vis, PropVis::Public) {
            continue;
        }
        if !first {
            out.push(b',');
        }
        first = false;
        if pretty {
            write_indent(depth, out);
        }
        encode_string(disp, flags, out)?;
        out.extend_from_slice(if pretty { b": " } else { b":" });
        encode(v, flags, depth + 1, seen, out)?;
    }
    if !first && pretty {
        write_indent(depth - 1, out);
    }
    out.push(b'}');
    Ok(())
}

fn encode_string(s: &[u8], flags: i64, out: &mut Vec<u8>) -> Result<(), ()> {
    const INVALID_UTF8_IGNORE: i64 = 1048576;
    const INVALID_UTF8_SUBSTITUTE: i64 = 2097152;
    let owned: String;
    let text = match std::str::from_utf8(s) {
        Ok(t) => t,
        Err(_) if flags & INVALID_UTF8_SUBSTITUTE != 0 => {
            owned = String::from_utf8_lossy(s).into_owned();
            &owned
        }
        Err(_) if flags & INVALID_UTF8_IGNORE != 0 => {
            owned = s.utf8_chunks().map(|c| c.valid()).collect();
            &owned
        }
        Err(_) => return Err(()),
    };

    const HEX_TAG: i64 = 1;
    const HEX_AMP: i64 = 2;
    const HEX_APOS: i64 = 4;
    const HEX_QUOT: i64 = 8;

    let bytes = text.as_bytes();
    out.reserve(bytes.len() + 2);
    out.push(b'"');

    let mut start = 0;
    let mut i = 0;
    while i < bytes.len() {
        let b = bytes[i];
        if b >= 0x20 && b < 0x80 && !matches!(b, b'"' | b'\\' | b'/' | b'<' | b'>' | b'&' | b'\'') {
            i += 1;
            continue;
        }
        if i > start {
            out.extend_from_slice(&bytes[start..i]);
        }
        if b < 0x80 {
            match b {
                b'<' if flags & HEX_TAG != 0 => out.extend_from_slice(b"\\u003C"),
                b'>' if flags & HEX_TAG != 0 => out.extend_from_slice(b"\\u003E"),
                b'&' if flags & HEX_AMP != 0 => out.extend_from_slice(b"\\u0026"),
                b'\'' if flags & HEX_APOS != 0 => out.extend_from_slice(b"\\u0027"),
                b'"' if flags & HEX_QUOT != 0 => out.extend_from_slice(b"\\u0022"),
                b'"' => out.extend_from_slice(b"\\\""),
                b'\\' => out.extend_from_slice(b"\\\\"),
                b'/' => {
                    if flags & UNESCAPED_SLASHES != 0 {
                        out.push(b'/');
                    } else {
                        out.extend_from_slice(b"\\/");
                    }
                }
                b'\n' => out.extend_from_slice(b"\\n"),
                b'\r' => out.extend_from_slice(b"\\r"),
                b'\t' => out.extend_from_slice(b"\\t"),
                0x08 => out.extend_from_slice(b"\\b"),
                0x0C => out.extend_from_slice(b"\\f"),
                c if c < 0x20 => unicode_escape(c as u32, out),
                other => out.push(other),
            }
            i += 1;
            start = i;
        } else {
            let ch = text[i..].chars().next().unwrap();
            if flags & UNESCAPED_UNICODE != 0
                && (!matches!(ch, '\u{2028}' | '\u{2029}')
                    || flags & UNESCAPED_LINE_TERMINATORS != 0)
            {
                out.extend_from_slice(&bytes[i..i + ch.len_utf8()]);
            } else {
                let cp = ch as u32;
                if cp > 0xFFFF {
                    let v = cp - 0x10000;
                    unicode_escape(0xD800 + (v >> 10), out);
                    unicode_escape(0xDC00 + (v & 0x3FF), out);
                } else {
                    unicode_escape(cp, out);
                }
            }
            i += ch.len_utf8();
            start = i;
        }
    }
    if start < bytes.len() {
        out.extend_from_slice(&bytes[start..]);
    }
    out.push(b'"');
    Ok(())
}

#[inline]
fn unicode_escape(cp: u32, out: &mut Vec<u8>) {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    out.extend_from_slice(b"\\u");
    out.push(HEX[((cp >> 12) & 0xF) as usize]);
    out.push(HEX[((cp >> 8) & 0xF) as usize]);
    out.push(HEX[((cp >> 4) & 0xF) as usize]);
    out.push(HEX[(cp & 0xF) as usize]);
}
