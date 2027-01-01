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
function done(string $notice = '', string $to = ''): never { if ($notice) $_SESSION['notice'] = $notice; header('Location: ./' . ($to ? "?page=$to" : ''), true, 303); exit; }
function site_save(array $site): void { write_file(DATA . '/site.json', json_encode($site, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR)); }
// The looks that js/festival.js can draw.
const LOOKS = ['diwali' => 'Diwali: diyas and marigold', 'navratri' => 'Navratri: marigold and petals', 'uttarayan' => 'Uttarayan: kites', 'holi' => 'Holi: colours', 'rakhi' => 'Raksha Bandhan: marigold, maroon', 'janmashtami' => 'Janmashtami: marigold, blue', 'tricolour' => 'Tricolour flags', 'christmas' => 'Christmas: lights and snow', 'newyear' => 'New Year: lights and confetti', 'wedding' => 'Wedding season: marigold, red'];
const MODES = ['auto' => 'Automatic, by date', 'on' => 'Always on', 'off' => 'Off'];
const PAGES = ['' => 'Details', 'festivals' => 'Festivals', 'sweets' => 'Sweets', 'password' => 'Password'];
function password_problem(string $p, string $again): string {
    if (strlen($p) < 10) return 'Use a password of at least 10 characters.';
    if (strlen($p) > 72) return 'Use a password of at most 72 characters.';
    return $p === $again ? '' : 'The two passwords do not match.';
}
$page = is_string($_GET['page'] ?? null) && isset(PAGES[$_GET['page']]) ? $_GET['page'] : '';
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
                site_save($site); done('Saved. The website now shows your changes.');
            }
        } elseif ($in && $do === 'sweets') {
            $site = site_load();
            foreach ($site['sweets'] as &$s) { $s['show'] = isset($_POST["show-{$s['id']}"]); $s['price'] = field("price-{$s['id']}", 40); } unset($s);
            site_save($site); done('Saved. The website now shows your changes.', 'sweets');
        } elseif ($in && in_array($do, ['festivals', 'add'], true)) {
            $site = site_load(); $site['festivalsOn'] = isset($_POST['festivalsOn']); $list = [];
            foreach ($site['festivals'] as $f) {
                $k = $f['id']; if (!isset($_POST["name-$k"])) { $list[] = $f; continue; }   // added in another window
                if (isset($_POST["delete-$k"])) continue;
                $day = function (string $n) { $v = field($n, 10); return preg_match('/^(\d{4})-(\d\d)-(\d\d)$/', $v, $m) && checkdate((int) $m[2], (int) $m[3], (int) $m[1]) ? $v : ''; };
                $f = ['id' => $k, 'name' => field("name-$k", 60) ?: 'Festival', 'theme' => isset(LOOKS[$raw("theme-$k")]) ? $raw("theme-$k") : $f['theme'], 'mode' => isset(MODES[$raw("mode-$k")]) ? $raw("mode-$k") : 'off', 'yearly' => isset($_POST["yearly-$k"]),
                    'from' => $day("from-$k"), 'to' => $day("to-$k"), 'title' => field("title-$k", 60), 'text' => field("text-$k", 90), 'button' => field("button-$k", 24)];
                if ($f['mode'] === 'auto' && (!$f['from'] || !$f['to'])) $error = "{$f['name']}: choose both dates, or turn it off.";
                elseif ($f['mode'] === 'auto' && $f['from'] > $f['to']) $error = "{$f['name']}: the last day is before the first day.";
                $list[] = $f;
            }
            $page = 'festivals'; $site['festivals'] = $list; $typed = $site;
            if (!$error) {
                if ($do === 'add') { $id = 'f' . bin2hex(random_bytes(4)); $site['festivals'][] = ['id' => $id, 'name' => 'New festival', 'theme' => 'wedding', 'mode' => 'off', 'yearly' => false, 'from' => '', 'to' => '', 'title' => '', 'text' => '', 'button' => '']; }
                site_save($site); done($do === 'add' ? 'Festival added at the end of the list. Fill it in, then save.' : 'Saved. The website now shows your changes.', 'festivals');
            }
        } elseif ($in && $do === 'password') {
            if (!try_allowed()) $error = 'Too many wrong tries. Wait 15 minutes, then try again.';
            elseif (!password_verify($raw('current'), $account['hash'])) $error = 'Your current password is not right.';
            elseif (!($error = password_problem($raw('password'), $raw('again')))) {
                $account['hash'] = password_hash($raw('password'), PASSWORD_DEFAULT); $account['version'] = bin2hex(random_bytes(16));
                private_write('account', $account); forgive(); enter($account); done('Your password is changed.', 'password');
            }
        } elseif (in_array($do, ['save', 'sweets', 'festivals', 'add', 'password', 'logout'], true)) $error = 'You were signed out. Please sign in again.';
    } catch (Throwable $e) { error_log((string) $e); $error = $e instanceof RuntimeException ? $e->getMessage() : 'Something went wrong. Nothing was saved.'; }
}
$csrf = '<input type="hidden" name="csrf" value="' . h($_SESSION['csrf']) . '">';
$site = $in ? $typed ?? site_load() : null;
if (in_array($raw('do'), ['password'], true) && $error) $page = 'password';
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
  <nav><?php foreach (PAGES as $k => $n): ?><a href="./<?= $k ? "?page=$k" : '' ?>"<?= $k === $page ? ' aria-current="page"' : '' ?>><?= $n ?></a><?php endforeach ?></nav>
<?php if ($page === ''): ?>
  <form method="post" action="./"><?= $csrf ?>
    <h1>Website details</h1>
    <label>Mobile number<small>Used for every call and WhatsApp button</small><input name="number" type="tel" required value="<?= $val('number') ?>"></label>
    <label>Email<small>Leave empty to hide it</small><input name="email" type="email" value="<?= $val('email') ?>"></label>
    <label>Address<input name="address" value="<?= $val('address') ?>"></label>
    <label>Opening hours<small>Leave empty to hide them</small><input name="hours" value="<?= $val('hours') ?>"></label>
    <button name="do" value="save">Save changes</button>
  </form>
<?php elseif ($page === 'sweets'): ?>
  <form method="post" action="./?page=sweets"><?= $csrf ?>
    <h1>Sweets on the website</h1>
    <p>Tick the ones to show. A price is optional, for example ₹900 per kg.</p>
    <ul><?php foreach ($site['sweets'] as $s): ?>
      <li><label class="tick"><input type="checkbox" name="show-<?= h($s['id']) ?>"<?= $s['show'] ? ' checked' : '' ?>><img src="../images/<?= h($s['id']) ?>.webp" width="64" height="48" alt=""><?= h($s['name']) ?></label>
      <input name="price-<?= h($s['id']) ?>" placeholder="Price" aria-label="Price of <?= h($s['name']) ?>" value="<?= h($s['price']) ?>"></li>
    <?php endforeach ?></ul>
    <button name="do" value="sweets">Save changes</button>
  </form>
<?php elseif ($page === 'festivals'): ?>
  <form method="post" action="./?page=festivals"><?= $csrf ?>
    <h1>Festivals</h1>
    <p>On these days the website shows a greeting, decorations and festive colours by itself. “Always on” wins over dates.</p>
    <label class="tick"><input type="checkbox" name="festivalsOn"<?= $site['festivalsOn'] ? ' checked' : '' ?>>Use festival looks on the website</label>
    <?php foreach ($site['festivals'] as $f): $k = h($f['id']); ?>
    <details class="fest"<?= $f['name'] === 'New festival' || ($error && str_starts_with($error, $f['name'] . ':')) ? ' open' : '' ?>><summary><b><?= h($f['name']) ?></b><span><?= $f['mode'] === 'on' ? 'Always on' : ($f['mode'] === 'off' ? 'Off' : ($f['from'] && $f['to'] ? date('j M', strtotime($f['from'])) . ' to ' . date($f['yearly'] ? 'j M' : 'j M Y', strtotime($f['to'])) . ($f['yearly'] ? ', every year' : '') : 'No dates')) ?></span></summary>
      <div class="two"><label>Name<input name="name-<?= $k ?>" value="<?= h($f['name']) ?>" maxlength="60"></label>
      <label>Look<select name="theme-<?= $k ?>"><?php foreach (LOOKS as $v => $n): ?><option value="<?= $v ?>"<?= $v === $f['theme'] ? ' selected' : '' ?>><?= h($n) ?></option><?php endforeach ?></select></label></div>
      <label>When to show<select name="mode-<?= $k ?>"><?php foreach (MODES as $v => $n): ?><option value="<?= $v ?>"<?= $v === $f['mode'] ? ' selected' : '' ?>><?= $n ?></option><?php endforeach ?></select></label>
      <div class="two"><label>First day<input type="date" name="from-<?= $k ?>" value="<?= h($f['from']) ?>"></label><label>Last day<input type="date" name="to-<?= $k ?>" value="<?= h($f['to']) ?>"></label></div>
      <label class="tick"><input type="checkbox" name="yearly-<?= $k ?>"<?= $f['yearly'] ? ' checked' : '' ?>>Same dates every year</label>
      <label>Greeting<small>Leave empty for the usual greeting</small><input name="title-<?= $k ?>" value="<?= h($f['title']) ?>" maxlength="60"></label>
      <label>Short line or offer<input name="text-<?= $k ?>" value="<?= h($f['text']) ?>" maxlength="90" placeholder="For example: gift boxes ready"></label>
      <label>Button<input name="button-<?= $k ?>" value="<?= h($f['button']) ?>" maxlength="24" placeholder="Order now"></label>
      <p><a href="../?festival=<?= $k ?>" target="_blank" rel="noopener">Preview the saved look</a></p>
      <label class="tick"><input type="checkbox" name="delete-<?= $k ?>">Delete this festival when I save</label>
    </details>
    <?php endforeach ?>
    <p class="acts"><button name="do" value="festivals">Save changes</button><button class="second" name="do" value="add">Save and add a festival</button></p>
  </form>
<?php else: ?>
    <form method="post" action="./?page=password"><?= $csrf ?>
      <h1>Change password</h1>
      <label>Current password<input name="current" type="password" required autocomplete="current-password"></label>
      <label>New password<small>At least 10 characters</small><input name="password" type="password" required minlength="10" autocomplete="new-password"></label>
      <label>New password again<input name="again" type="password" required autocomplete="new-password"></label>
      <button name="do" value="password">Change password</button>
    </form>
<?php endif ?>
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
