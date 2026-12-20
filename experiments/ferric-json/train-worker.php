<?php
declare(strict_types=1);

// Training traffic is intentionally different from public/*.php.
$handle = static function (): void {
    header('Content-Type: application/json');
    $path = explode('?', $_SERVER['REQUEST_URI'], 2)[0];
    if ($path === '/orders.php') {
        $order = json_decode(file_get_contents('php://input'), true);
        $total = 0;
        foreach ($order['lines'] as $line) {
            $total += $line['price'] * $line['quantity'];
        }
        echo json_encode([$order['name'], $total, $total * 105], JSON_UNESCAPED_UNICODE);
        return;
    }
    if ($path === '/work.php') {
        $numbers = [];
        for ($i = 0; $i < 143; ++$i) {
            $numbers[] = ($i * $i + 5 * $i + 71) % 167;
        }
        sort($numbers);
        echo json_encode([$numbers[70], array_sum($numbers), base64_encode('worker')]);
        return;
    }
    if ($path !== '/catalog.php') {
        http_response_code(404);
        echo '[]';
        return;
    }
    $n = min(180, max(1, (int) ($_GET['size'] ?? 8)));
    $rows = [];
    for ($i = 0; $i < $n; ++$i) {
        $rows[] = [
            'sku' => 700 + $i,
            'name' => ($i % 3 === 0 ? '工具' : 'parts') . '-' . $i,
            'label' => str_repeat('inventory_' . $i . ' ', 7),
            'prices' => [$i * 12, $i * 9],
            'in_stock' => $i % 5 !== 0,
        ];
    }
    echo json_encode(['results' => $rows, 'more' => true], JSON_UNESCAPED_UNICODE);
};
while (php_server_handle_request($handle) === true) {
    gc_collect_cycles();
}
