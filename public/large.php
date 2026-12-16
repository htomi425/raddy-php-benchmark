<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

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
