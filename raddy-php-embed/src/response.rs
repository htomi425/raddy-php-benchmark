/// Match the first CGI separator accepted by FerricPHP, without searching the
/// body for a second kind of line ending after the headers are complete.
pub(super) fn head_end(buf: &[u8]) -> Option<usize> {
    for (i, &byte) in buf.iter().enumerate() {
        if byte != b'\n' {
            continue;
        }
        let head = &buf[..=i];
        if head.ends_with(b"\r\n\r\n") || head.ends_with(b"\n\n") {
            return Some(head.len());
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::head_end;
    use php_server::cgi;

    #[test]
    fn keeps_the_body_intact() {
        let body = b"\0\xff\r\n\r\n\n\n";
        for head in [b"X: a\r\n\r\n".as_slice(), b"X: b\n\n"] {
            let response = [head, body].concat();
            let offset = head_end(&response).unwrap();
            assert_eq!(offset, head.len());
            assert_eq!(&response[offset..], body);
        }
        assert_eq!(head_end(b"X: c\r\n\r"), None);
    }

    #[test]
    fn agrees_with_ferric_on_mixed_and_incomplete_lines() {
        // Every byte other than CR and LF is equivalent for both searches.
        // Include both orders of the two separators and truncated prefixes.
        for len in 0..=9 {
            for mut value in 0..3_usize.pow(len) {
                let mut input = [0; 9];
                let buf = &mut input[..len as usize];
                for byte in buf.iter_mut() {
                    *byte = b"x\r\n"[value % 3];
                    value /= 3;
                }
                assert_eq!(head_end(buf), cgi::head_end(buf), "{buf:?}");
            }
        }
    }
}
