<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');

$raw = file_get_contents('php://input');
if ($raw === false || $raw === '') {
    http_response_code(400);
    echo json_encode(['status' => 'error', 'message' => 'empty body'], JSON_UNESCAPED_UNICODE);
    exit;
}

$payload = json_decode($raw, true);
if (!is_array($payload) || !isset($payload['user'], $payload['items']) || !is_array($payload['items'])) {
    http_response_code(400);
    echo json_encode(['status' => 'error', 'message' => 'invalid payload'], JSON_UNESCAPED_UNICODE);
    exit;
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
