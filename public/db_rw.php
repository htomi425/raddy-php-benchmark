<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

if (!class_exists('mysqli')) {
    http_response_code(501);
    echo json_encode([
        'status' => 'unsupported',
        'message' => 'mysqli extension is not available in this runtime',
    ], JSON_UNESCAPED_UNICODE);
    exit;
}

mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);

$host = getenv('DB_HOST') ?: 'mysql';
$user = getenv('DB_USER') ?: 'bench';
$pass = getenv('DB_PASS') ?: 'benchpass';
$name = getenv('DB_NAME') ?: 'benchdb';
$port = (int) (getenv('DB_PORT') ?: 3306);

try {
    $db = new mysqli($host, $user, $pass, $name, $port);
    $db->set_charset('utf8mb4');

    $startId = random_int(1, 980);
    $endId = $startId + 19;

    $db->begin_transaction();

    $sel = $db->prepare('SELECT id, title, payload, updated_at FROM items WHERE id BETWEEN ? AND ? ORDER BY id ASC LIMIT 20');
    $sel->bind_param('ii', $startId, $endId);
    $sel->execute();
    $rows = $sel->get_result()->fetch_all(MYSQLI_ASSOC);
    $sel->close();

    $upd = $db->prepare('UPDATE items SET updated_at = CURRENT_TIMESTAMP WHERE id = ?');
    $upd->bind_param('i', $startId);
    $upd->execute();
    $upd->close();

    $db->commit();
    $db->close();

    http_response_code(200);
    echo json_encode([
        'status' => 'ok',
        'count' => count($rows),
        'updated_id' => $startId,
    ], JSON_UNESCAPED_UNICODE);
} catch (Throwable $e) {
    http_response_code(500);
    echo json_encode([
        'status' => 'error',
        'message' => $e->getMessage(),
    ], JSON_UNESCAPED_UNICODE);
}
