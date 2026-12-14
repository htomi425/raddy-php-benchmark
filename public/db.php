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
    $targetId = isset($_GET['id']) ? max(1, min(1000, (int) $_GET['id'])) : random_int(1, 100);
    $stmt = $db->prepare('SELECT id, title, payload, updated_at FROM items WHERE id = ? LIMIT 1');
    $stmt->bind_param('i', $targetId);
    $stmt->execute();
    $row = $stmt->get_result()->fetch_assoc();
    $stmt->close();
    $db->close();
    http_response_code(200);
    echo json_encode([
        'status' => 'ok',
        'data' => $row ?? ['id' => $targetId, 'title' => 'fallback'],
    ], JSON_UNESCAPED_UNICODE);
} catch (Throwable $e) {
    http_response_code(500);
    echo json_encode([
        'status' => 'error',
        'message' => $e->getMessage(),
    ], JSON_UNESCAPED_UNICODE);
}
