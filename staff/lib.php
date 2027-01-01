<?php
// Shared helpers for the staff portal.
declare(strict_types=1);
if (realpath($_SERVER['SCRIPT_FILENAME'] ?? '') === __FILE__) { http_response_code(404); exit; }

const GUARD = "<?php exit; ?>\n";            // keeps private files unreadable over the web
const IDLE = 1800;                            // sign out after 30 minutes without activity
const TRIES = 5;                              // wrong passwords allowed in 15 minutes
const WINDOW = 900;
define('DATA', dirname(__DIR__) . '/data');
define('PRIVATE_DIR', __DIR__ . '/private');

function h(?string $s): string { return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8'); }

function write_file(string $path, string $text): void {
    $tmp = tempnam(dirname($path), 'tmp');
    if ($tmp === false || file_put_contents($tmp, $text) === false) throw new RuntimeException('The file could not be saved. Check that the folder is writable.');
    chmod($tmp, 0644);
    if (!rename($tmp, $path)) { @unlink($tmp); throw new RuntimeException('The file could not be saved. Check that the folder is writable.'); }
}
function private_read(string $name): ?array {
    $path = PRIVATE_DIR . "/$name.php";
    if (!is_file($path)) return null;
    $data = json_decode(substr((string) file_get_contents($path), strlen(GUARD)), true);
    return is_array($data) ? $data : null;
}
function private_write(string $name, array $data): void {
    write_file(PRIVATE_DIR . "/$name.php", GUARD . json_encode($data));
    chmod(PRIVATE_DIR . "/$name.php", 0600);
}

// Counts wrong attempts for each visitor address and for the portal as a whole.
function attempts(callable $change): array {
    $f = fopen(PRIVATE_DIR . '/attempts.php', 'c+');
    if (!$f || !flock($f, LOCK_EX)) throw new RuntimeException('The staff/private folder is not writable.');
    $list = json_decode(substr((string) stream_get_contents($f), strlen(GUARD)), true) ?: [];
    $now = time();
    foreach ($list as $k => $times) { $list[$k] = array_values(array_filter($times, fn($t) => $t > $now - WINDOW)); if (!$list[$k]) unset($list[$k]); }
    $list = $change($list, $now);
    ftruncate($f, 0); rewind($f); fwrite($f, GUARD . json_encode($list)); fflush($f); flock($f, LOCK_UN); fclose($f);
    return $list;
}
function visitor(): string { return hash('sha256', $_SERVER['REMOTE_ADDR'] ?? ''); }
// Counts this try before the password is checked, so parallel guesses cannot slip through.
function try_allowed(): bool {
    $me = visitor(); $ok = false;
    attempts(function ($l, $now) use ($me, &$ok) {
        $ok = count($l[$me] ?? []) < TRIES && count($l['all'] ?? []) < TRIES * 10;
        if ($ok) { $l[$me][] = $now; $l['all'][] = $now; }
        return $l;
    });
    return $ok;
}
function forgive(): void { $me = visitor(); attempts(function ($l) use ($me) { unset($l[$me]); return $l; }); }

function site_load(): array {
    $base = json_decode((string) file_get_contents(DATA . '/default.json'), true);
    $live = is_file(DATA . '/site.json') ? json_decode((string) file_get_contents(DATA . '/site.json'), true) : null;
    return is_array($live) ? $live + $base : $base;   // parts that are new in this version come from the defaults
}
function field(string $name, int $max): string {
    $v = $_POST[$name] ?? '';
    $v = is_string($v) ? trim(preg_replace('/[\x00-\x1F\x7F]+/u', ' ', $v) ?? '') : '';
    return mb_substr($v, 0, $max);
}
