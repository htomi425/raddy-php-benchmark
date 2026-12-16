<?php
declare(strict_types=1);

$dbHost = getenv('DB_HOST') ?: 'mysql';
$dbUser = getenv('DB_USER') ?: 'bench';
$dbPass = getenv('DB_PASS') ?: 'benchpass';
$dbName = getenv('DB_NAME') ?: 'benchdb';
$dbPort = (int) (getenv('DB_PORT') ?: 3306);

/** @var ?mysqli $db */
$db = null;
/** @var ?mysqli_stmt $stmtRead */
$stmtRead = null;
/** @var ?mysqli_stmt $stmtRwSel */
$stmtRwSel = null;
/** @var ?mysqli_stmt $stmtRwUpd */
$stmtRwUpd = null;

$resetDb = static function () use (&$db, &$stmtRead, &$stmtRwSel, &$stmtRwUpd): void {
    foreach ([$stmtRead, $stmtRwSel, $stmtRwUpd] as $st) {
        if ($st instanceof mysqli_stmt) {
            try {
                $st->close();
            } catch (Throwable) {
            }
        }
    }
    $stmtRead = null;
    $stmtRwSel = null;
    $stmtRwUpd = null;
    if ($db instanceof mysqli) {
        try {
            $db->close();
        } catch (Throwable) {
        }
    }
    $db = null;
};

$ensureDb = static function () use (&$db, $dbHost, $dbUser, $dbPass, $dbName, $dbPort): mysqli {
    if ($db === null) {
        mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
        $conn = new mysqli($dbHost, $dbUser, $dbPass, $dbName, $dbPort);
        $conn->set_charset('utf8mb4');
        $db = $conn;
    }
    return $db;
};

$handler = static function () use (&$stmtRead, &$stmtRwSel, &$stmtRwUpd, $ensureDb, $resetDb): void {
    header('Content-Type: application/json; charset=utf-8');

    $uri = $_SERVER['REQUEST_URI'] ?? '/index.php';
    $qpos = strpos($uri, '?');
    $path = $qpos === false ? $uri : substr($uri, 0, $qpos);

    if ($path === '/' || $path === '/index.php') {
        $data = [];
        for ($i = 0; $i < 200; $i++) {
            $data[] = [
                'id' => $i,
                'hash' => md5((string) $i),
                'val' => $i * 3,
            ];
        }
        echo json_encode([
            'status' => 'ok',
            'count' => count($data),
            'sample' => $data[100],
        ], JSON_UNESCAPED_UNICODE);
        return;
    }

    if ($path === '/post.php') {
        $raw = file_get_contents('php://input');
        if ($raw === false || $raw === '') {
            http_response_code(400);
            echo json_encode(['status' => 'error', 'message' => 'empty body'], JSON_UNESCAPED_UNICODE);
            return;
        }
        $payload = json_decode($raw, true);
        if (!is_array($payload) || !isset($payload['user'], $payload['items']) || !is_array($payload['items'])) {
            http_response_code(400);
            echo json_encode(['status' => 'error', 'message' => 'invalid payload'], JSON_UNESCAPED_UNICODE);
            return;
        }
        $sum = 0;
        foreach ($payload['items'] as $v) {
            $sum += (int) $v;
        }
        echo json_encode([
            'status' => 'ok',
            'user' => (string) $payload['user'],
            'count' => count($payload['items']),
            'sum' => $sum,
            'digest' => md5($raw),
        ], JSON_UNESCAPED_UNICODE);
        return;
    }

    if ($path === '/large.php') {
        $items = [];
        for ($i = 1; $i <= 300; $i++) {
            $items[] = [
                'id' => $i,
                'slug' => 'benchmark-item-' . $i,
                'summary' => str_repeat('payload-chunk-' . $i . '-', 5),
                'tags' => ['rust', 'php', 'raddy', 'distroless'],
                'checksum' => md5((string) $i),
            ];
        }
        echo json_encode([
            'status' => 'ok',
            'count' => count($items),
            'items' => $items,
        ], JSON_UNESCAPED_UNICODE);
        return;
    }

    if ($path === '/db.php') {
        if (!class_exists('mysqli')) {
            http_response_code(501);
            echo json_encode([
                'status' => 'unsupported',
                'message' => 'mysqli extension is not available in this runtime',
            ], JSON_UNESCAPED_UNICODE);
            return;
        }
        $targetId = isset($_GET['id']) ? max(1, min(1000, (int) $_GET['id'])) : random_int(1, 100);
        for ($attempt = 0; $attempt < 2; $attempt++) {
            try {
                $conn = $ensureDb();
                if ($stmtRead === null) {
                    $stmtRead = $conn->prepare('SELECT id, title, payload, updated_at FROM items WHERE id = ? LIMIT 1');
                }
                $stmtRead->bind_param('i', $targetId);
                $stmtRead->execute();
                $res = $stmtRead->get_result();
                $row = $res->fetch_assoc();
                $res->free();
                http_response_code(200);
                echo json_encode([
                    'status' => 'ok',
                    'data' => $row ?? ['id' => $targetId, 'title' => 'fallback'],
                ], JSON_UNESCAPED_UNICODE);
                return;
            } catch (Throwable $e) {
                $resetDb();
                if ($attempt === 1) {
                    http_response_code(500);
                    echo json_encode([
                        'status' => 'error',
                        'message' => $e->getMessage(),
                    ], JSON_UNESCAPED_UNICODE);
                    return;
                }
            }
        }
        return;
    }

    if ($path === '/db_rw.php') {
        if (!class_exists('mysqli')) {
            http_response_code(501);
            echo json_encode([
                'status' => 'unsupported',
                'message' => 'mysqli extension is not available in this runtime',
            ], JSON_UNESCAPED_UNICODE);
            return;
        }
        $startId = random_int(1, 980);
        $endId = $startId + 19;
        for ($attempt = 0; $attempt < 2; $attempt++) {
            try {
                $conn = $ensureDb();
                if ($stmtRwSel === null) {
                    $stmtRwSel = $conn->prepare('SELECT id, title, payload, updated_at FROM items WHERE id BETWEEN ? AND ? ORDER BY id ASC LIMIT 20');
                }
                if ($stmtRwUpd === null) {
                    $stmtRwUpd = $conn->prepare('UPDATE items SET updated_at = CURRENT_TIMESTAMP WHERE id = ?');
                }
                $conn->begin_transaction();
                $stmtRwSel->bind_param('ii', $startId, $endId);
                $stmtRwSel->execute();
                $res = $stmtRwSel->get_result();
                $rows = $res->fetch_all(MYSQLI_ASSOC);
                $res->free();

                $stmtRwUpd->bind_param('i', $startId);
                $stmtRwUpd->execute();

                $conn->commit();
                http_response_code(200);
                echo json_encode([
                    'status' => 'ok',
                    'count' => count($rows),
                    'updated_id' => $startId,
                ], JSON_UNESCAPED_UNICODE);
                return;
            } catch (Throwable $e) {
                $resetDb();
                if ($attempt === 1) {
                    http_response_code(500);
                    echo json_encode([
                        'status' => 'error',
                        'message' => $e->getMessage(),
                    ], JSON_UNESCAPED_UNICODE);
                    return;
                }
            }
        }
        return;
    }

    http_response_code(404);
    echo json_encode(['status' => 'error', 'message' => 'not found'], JSON_UNESCAPED_UNICODE);
};

$runner = function_exists('frankenphp_handle_request')
    ? 'frankenphp_handle_request'
    : 'php_server_handle_request';

while ($runner($handler)) {
    gc_collect_cycles();
}
