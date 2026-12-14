<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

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
