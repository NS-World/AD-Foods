<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';

$https = ($_SERVER['HTTPS'] ?? 'off') !== 'off' && ($_SERVER['HTTPS'] ?? '') !== '' || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https';
session_name('aaradhana_staff');
session_set_cookie_params(['lifetime' => 0, 'path' => '/', 'httponly' => true, 'secure' => $https, 'samesite' => 'Strict']);
ini_set('session.use_strict_mode', '1');
session_start();
header("Content-Security-Policy: default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");
header('X-Content-Type-Options: nosniff'); header('Referrer-Policy: same-origin'); header('Cache-Control: no-store'); header('X-Robots-Tag: noindex, nofollow');

$_SESSION['csrf'] ??= bin2hex(random_bytes(32));
$error = ''; $notice = $_SESSION['notice'] ?? ''; unset($_SESSION['notice']);
$account = private_read('account');
$code = (string) (require __DIR__ . '/setup-code.php');

$in = $account && ($_SESSION['version'] ?? null) === ($account['version'] ?? '') && time() - ($_SESSION['seen'] ?? 0) < IDLE;
if ($in) $_SESSION['seen'] = time(); else unset($_SESSION['version'], $_SESSION['seen']);

function enter(array $account): void { session_regenerate_id(true); $_SESSION['version'] = $account['version']; $_SESSION['seen'] = time(); $_SESSION['csrf'] = bin2hex(random_bytes(32)); }
function done(string $notice = ''): never { if ($notice) $_SESSION['notice'] = $notice; header('Location: ./', true, 303); exit; }
function password_problem(string $p, string $again): string {
    if (strlen($p) < 10) return 'Use a password of at least 10 characters.';
    if (strlen($p) > 72) return 'Use a password of at most 72 characters.';
    return $p === $again ? '' : 'The two passwords do not match.';
}
$raw = fn(string $k): string => is_string($_POST[$k] ?? null) ? $_POST[$k] : '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    try {
        $do = $raw('do');
        if (!hash_equals($_SESSION['csrf'], $raw('csrf'))) $error = 'This page was open too long. Please try again.';
        elseif ($do === 'login' && $account) {
            if (!try_allowed()) $error = 'Too many wrong tries. Wait 15 minutes, then try again.';
            else {
                $right = password_verify($raw('password'), $account['hash']);
                if ($right && hash_equals(mb_strtolower($account['user']), mb_strtolower(field('user', 60)))) { forgive(); enter($account); done(); }
                $error = 'The username or password is not right.';
            }
        } elseif ($do === 'setup' && !$account && strlen($code) >= 8) {
            $user = field('user', 60);
            if (!try_allowed()) $error = 'Too many wrong tries. Wait 15 minutes, then try again.';
            elseif (!hash_equals($code, $raw('code'))) $error = 'The setup code is not right.';
            elseif ($user === '') $error = 'Enter a username.';
            elseif (!($error = password_problem($raw('password'), $raw('again')))) {
                $account = ['user' => $user, 'hash' => password_hash($raw('password'), PASSWORD_DEFAULT), 'version' => bin2hex(random_bytes(16))];
                private_write('account', $account); forgive(); enter($account); done('Your account is ready.');
            }
        } elseif ($in && $do === 'logout') { $_SESSION = []; session_regenerate_id(true); done(); }
        elseif ($in && $do === 'save') {
            $site = site_load();
            $number = field('number', 24); $digits = preg_replace('/\D/', '', $number); $email = field('email', 120);
            if (strlen($digits) === 10) { $number = '+91 ' . substr($digits, 0, 5) . ' ' . substr($digits, 5); $digits = "91$digits"; }
            if (!preg_match('/^\+?[\d\s()-]+$/', $number) || strlen($digits) < 11 || strlen($digits) > 15) $error = 'Enter a full mobile number, such as +91 98765 43210.';
            elseif ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) $error = 'Check the email address.';
            else {
                $site['number'] = $number; $site['email'] = $email; $site['address'] = field('address', 200); $site['hours'] = field('hours', 100);
                foreach ($site['sweets'] as &$s) { $s['show'] = isset($_POST["show-{$s['id']}"]); $s['price'] = field("price-{$s['id']}", 40); } unset($s);
                write_file(DATA . '/site.json', json_encode($site, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR));
                done('Saved. The website now shows your changes.');
            }
        } elseif ($in && $do === 'password') {
            if (!try_allowed()) $error = 'Too many wrong tries. Wait 15 minutes, then try again.';
            elseif (!password_verify($raw('current'), $account['hash'])) $error = 'Your current password is not right.';
            elseif (!($error = password_problem($raw('password'), $raw('again')))) {
                $account['hash'] = password_hash($raw('password'), PASSWORD_DEFAULT); $account['version'] = bin2hex(random_bytes(16));
                private_write('account', $account); forgive(); enter($account); done('Your password is changed.');
            }
        } elseif (in_array($do, ['save', 'password', 'logout'], true)) $error = 'You were signed out. Please sign in again.';
    } catch (Throwable $e) { error_log((string) $e); $error = $e instanceof RuntimeException ? $e->getMessage() : 'Something went wrong. Nothing was saved.'; }
}
$csrf = '<input type="hidden" name="csrf" value="' . h($_SESSION['csrf']) . '">';
$site = $in ? site_load() : null;
// after an error, keep what the person typed
$val = fn(string $k): string => h($error && $raw('do') === 'save' ? $raw($k) : ($site[$k] ?? ''));
?>
<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8"><title>Staff login</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<link rel="icon" href="../images/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="staff.css">
</head>
<body>
<header><a href="../"><img src="../images/logo.svg" width="119" height="60" alt="Aaradhana Dairy Farm website"></a>
<?php if ($in): ?><form method="post"><?= $csrf ?><button class="plain" name="do" value="logout">Sign out</button></form><?php endif ?></header>
<main>
<?php if ($error): ?><p class="msg bad" role="alert"><?= h($error) ?></p><?php elseif ($notice): ?><p class="msg" role="status"><?= h($notice) ?></p><?php endif ?>
<?php if ($in): ?>
  <form method="post"><?= $csrf ?>
    <h1>Website details</h1>
    <label>Mobile number<small>Used for every call and WhatsApp button</small><input name="number" type="tel" required value="<?= $val('number') ?>"></label>
    <label>Email<small>Leave empty to hide it</small><input name="email" type="email" value="<?= $val('email') ?>"></label>
    <label>Address<input name="address" value="<?= $val('address') ?>"></label>
    <label>Opening hours<small>Leave empty to hide them</small><input name="hours" value="<?= $val('hours') ?>"></label>
    <h2>Sweets on the website</h2>
    <p>Tick the ones to show. A price is optional, for example ₹900 per kg.</p>
    <ul><?php foreach ($site['sweets'] as $s): $typed = $error && $raw('do') === 'save'; ?>
      <li><label class="tick"><input type="checkbox" name="show-<?= h($s['id']) ?>"<?= ($typed ? isset($_POST["show-{$s['id']}"]) : $s['show']) ? ' checked' : '' ?>><img src="../images/<?= h($s['id']) ?>.webp" width="64" height="48" alt=""><?= h($s['name']) ?></label>
      <input name="price-<?= h($s['id']) ?>" placeholder="Price" aria-label="Price of <?= h($s['name']) ?>" value="<?= h($typed ? $raw("price-{$s['id']}") : $s['price']) ?>"></li>
    <?php endforeach ?></ul>
    <button name="do" value="save">Save changes</button>
  </form>
  <details><summary>Change password</summary>
    <form method="post"><?= $csrf ?>
      <label>Current password<input name="current" type="password" required autocomplete="current-password"></label>
      <label>New password<small>At least 10 characters</small><input name="password" type="password" required minlength="10" autocomplete="new-password"></label>
      <label>New password again<input name="again" type="password" required autocomplete="new-password"></label>
      <button name="do" value="password">Change password</button>
    </form></details>
<?php elseif ($account): ?>
  <form method="post"><?= $csrf ?>
    <h1>Staff login</h1>
    <label>Username<input name="user" required autocomplete="username"></label>
    <label>Password<input name="password" type="password" required autocomplete="current-password"></label>
    <button name="do" value="login">Sign in</button>
  </form>
<?php elseif (strlen($code) >= 8): ?>
  <form method="post"><?= $csrf ?>
    <h1>Create the staff account</h1>
    <label>Setup code<small>The code you typed in staff/setup-code.php</small><input name="code" type="password" required autocomplete="off"></label>
    <label>Username<input name="user" required autocomplete="username"></label>
    <label>Password<small>At least 10 characters</small><input name="password" type="password" required minlength="10" autocomplete="new-password"></label>
    <label>Password again<input name="again" type="password" required autocomplete="new-password"></label>
    <button name="do" value="setup">Create account</button>
  </form>
<?php else: ?>
  <h1>Staff login is not set up yet</h1>
  <p>Open the file staff/setup-code.php on your hosting, type a code of at least 8 characters, and reload this page.</p>
<?php endif ?>
</main>
</body>
</html>
