// Archive old Instagram reels from a Mac (JavaScript for Automation, no installs).
// Uses the login of the browser: env IG_SID = value of the "sessionid" cookie.
//   osascript -l JavaScript ig_mac.js test CODE      -> archive one reel, print answer
//   osascript -l JavaScript ig_mac.js run  REFCODE   -> archive every reel older than REFCODE
ObjC.import('Foundation');

var ALPHA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
var UA = 'Instagram 449.0.0.52.84 Android (34/14; 480dpi; 1344x2992; Google/google; Pixel 8 Pro; husky; husky; ru_RU; 1079242191)';

function env(k) {
  var v = $.NSProcessInfo.processInfo.environment.objectForKey(k);
  return (!v || v.isNil()) ? '' : v.js;
}

var HOME = env('HOME');
function readFile(f) { try { return APPX.read(Path(f)).trim(); } catch (e) { return ''; } }
var APPX = Application.currentApplication(); APPX.includeStandardAdditions = true;
var SAVED = readFile(HOME + '/.ig_app_auth'); // "Bearer IGT:2:..." from app login
var RAW = env('IG_SID').trim();
var SID = RAW;
var m = RAW.match(/(?:^|;\s*)sessionid=([^;\s]+)/);
if (m) SID = m[1];
var UID = decodeURIComponent(SID).split(':')[0];
if (!/^\d+$/.test(UID)) SID = '';
if (SAVED) {
  try {
    var J = JSON.parse(decodeURIComponent(escape(String.fromCharCode.apply(null, b64d(SAVED.replace(/^Bearer IGT:2:/, ''))))));
    SID = encodeURIComponent(J.sessionid); UID = String(J.ds_user_id);
  } catch (e) { SAVED = ''; }
}

function b64d(s) {
  var t = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/', o = [], buf = 0, bits = 0;
  s = s.replace(/[^A-Za-z0-9+/]/g, '');
  for (var i = 0; i < s.length; i++) {
    buf = (buf << 6) | t.indexOf(s[i]); bits += 6;
    if (bits >= 8) { bits -= 8; o.push((buf >> bits) & 255); }
  }
  return o;
}

function b64(s) {
  var t = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/', o = '', i = 0;
  while (i < s.length) {
    var a = s.charCodeAt(i++), b = s.charCodeAt(i++), c = s.charCodeAt(i++);
    var n = (a << 16) | ((b || 0) << 8) | (c || 0);
    o += t[(n >> 18) & 63] + t[(n >> 12) & 63] + (isNaN(b) ? '=' : t[(n >> 6) & 63]) + (isNaN(c) ? '=' : t[n & 63]);
  }
  return o;
}

var DEV = 'android-' + (Math.random().toString(16).slice(2, 10) + Math.random().toString(16).slice(2, 10)).slice(0, 16);
function uuid() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
    var r = Math.random() * 16 | 0; return (c === 'x' ? r : (r & 3 | 8)).toString(16);
  });
}
var UUID = uuid();

var APP = Application.currentApplication();
APP.includeStandardAdditions = true;

function q(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'"; }

function req(method, url, body, noAuth) {
  var h = {
    'User-Agent': UA,
    'X-IG-App-ID': '567067343352427',
    'Accept-Language': 'ru-RU',
    'Cookie': 'sessionid=' + SID + '; ds_user_id=' + UID,
    'Authorization': SAVED || ('Bearer IGT:2:' + b64(JSON.stringify({ds_user_id: UID, sessionid: decodeURIComponent(SID)}))),
    'X-IG-Device-ID': UUID,
    'X-IG-Android-ID': DEV,
    'IG-U-DS-USER-ID': UID
  };
  var cmd = 'curl -sS -m 60 -X ' + method;
  if (noAuth) { delete h['Cookie']; delete h['Authorization']; delete h['IG-U-DS-USER-ID']; }
  cmd += ' -D /tmp/ig_hdr.txt';
  for (var k in h) cmd += ' -H ' + q(k + ': ' + h[k]);
  if (body) cmd += ' -H ' + q('Content-Type: application/x-www-form-urlencoded; charset=UTF-8') + ' --data-raw ' + q(body);
  cmd += " -w '\\n__STATUS__%{http_code}' " + q(url) + ' 2>&1 || true';
  var out = APP.doShellScript(cmd, {alteringLineEndings: false});
  var i = out.lastIndexOf('__STATUS__');
  var status = i >= 0 ? Number(out.slice(i + 10)) : 0;
  var text = i >= 0 ? out.slice(0, i).replace(/\n$/, '') : out;
  return {status: status, text: text};
}

function pkOf(code) {
  // shortcode -> numeric id, as a decimal string (too big for JS numbers)
  var digits = [0];
  for (var i = 0; i < code.length; i++) {
    var carry = ALPHA.indexOf(code[i]);
    for (var j = 0; j < digits.length; j++) {
      var v = digits[j] * 64 + carry;
      digits[j] = v % 10;
      carry = Math.floor(v / 10);
    }
    while (carry > 0) { digits.push(carry % 10); carry = Math.floor(carry / 10); }
  }
  return digits.reverse().join('');
}

function timeOf(code) {
  // creation time (seconds) from the id: id >> 23 = ms since 2011-08-24
  var pk = pkOf(code), ms = 0;
  // divide decimal string by 2^23
  var rem = 0, q = '';
  for (var i = 0; i < pk.length; i++) {
    var cur = rem * 10 + Number(pk[i]);
    q += Math.floor(cur / 8388608);
    rem = cur % 8388608;
  }
  ms = Number(q.replace(/^0+/, '') || '0');
  return (ms + 1314220021721) / 1000;
}


function archiveOnce(code, variant) {
  var pk = pkOf(code), mid = pk + '_' + UID, body;
  if (variant === 1) {
    var data = {media_id: mid, _uid: UID, _uuid: UUID, device_id: DEV};
    body = 'signed_body=SIGNATURE.' + encodeURIComponent(JSON.stringify(data));
  } else {
    body = 'media_id=' + mid + '&_uid=' + UID + '&_uuid=' + UUID;
  }
  var url = 'https://i.instagram.com/api/v1/media/' + (variant === 3 ? pk : mid) + '/only_me/';
  var r = req('POST', url, body);
  var ok = r.status === 200 && r.text.indexOf('"status":"ok"') >= 0;
  return {ok: ok, status: r.status, text: r.text.slice(0, 160)};
}

var GOOD = 0;
function archive(code) {
  if (GOOD) return archiveOnce(code, GOOD);
  var last;
  for (var v = 1; v <= 3; v++) {
    last = archiveOnce(code, v);
    console.log('вариант ' + v + ': ' + last.status + ' ' + last.text);
    if (last.ok) { GOOD = v; return last; }
    delay(3);
  }
  return last;
}

var FULL = false;
function listOld(cutoff) {
  var out = [], maxId = '', pages = 0, total = 0;
  while (true) {
    var r = req('GET', 'https://i.instagram.com/api/v1/feed/user/' + UID + '/?count=33' + (maxId ? '&max_id=' + maxId : ''));
    if (r.status !== 200) { console.log('list error ' + r.status + ' ' + r.text.slice(0, 160)); break; }
    var j = JSON.parse(r.text);
    (j.items || []).forEach(function (it) {
      total++;
      if (it.product_type === 'clips' && it.taken_at < cutoff) out.push(FULL ? it : it.code);
    });
    pages++;
    if (!j.more_available || !j.next_max_id) break;
    maxId = j.next_max_id;
    delay(2 + Math.random() * 2);
  }
  console.log('posts seen: ' + total + ', old reels to archive: ' + out.length);
  return out.reverse(); // oldest first
}

function signed(o) { return 'signed_body=SIGNATURE.' + encodeURIComponent(JSON.stringify(o)); }
function ask(text, hidden) {
  return APP.displayDialog(text, {defaultAnswer: '', hiddenAnswer: !!hidden, buttons: ['OK'], defaultButton: 'OK'}).textReturned;
}
function saveAuth() {
  var hdr = APP.doShellScript('cat /tmp/ig_hdr.txt || true');
  var m2 = hdr.match(/ig-set-authorization: *(Bearer IGT:2:[A-Za-z0-9+/=]+)/i);
  if (!m2) return false;
  APP.doShellScript('umask 077; printf %s ' + q(m2[1]) + ' > ' + q(HOME + '/.ig_app_auth'));
  return true;
}
function login() {
  var user = ask('Логин Instagram', false), pass = ask('Пароль Instagram', true);
  var base = {phone_id: UUID, guid: UUID, device_id: DEV, adid: uuid(), google_tokens: '[]', login_attempt_count: '0',
              jazoest: '22' + Math.floor(Math.random() * 900 + 100), country_codes: '[{"country_code":"7","source":["default"]}]'};
  var d = JSON.parse(JSON.stringify(base));
  d.username = user; d.enc_password = '#PWD_INSTAGRAM:0:' + Math.floor(Date.now() / 1000) + ':' + pass;
  var r = req('POST', 'https://i.instagram.com/api/v1/accounts/login/', signed(d), true);
  if (r.text.indexOf('two_factor_required') >= 0) {
    var tf = JSON.parse(r.text).two_factor_info || {};
    var code = ask('Код из SMS (или из приложения-аутентификатора)', false);
    var d2 = {verification_code: code.replace(/\s/g, ''), two_factor_identifier: tf.two_factor_identifier, username: user,
              device_id: DEV, guid: UUID, trust_this_device: '1', verification_method: tf.totp_two_factor_on ? '3' : '1'};
    r = req('POST', 'https://i.instagram.com/api/v1/accounts/two_factor_login/', signed(d2), true);
  }
  if (r.status === 200 && saveAuth()) return 'ВХОД OK. Теперь можно архивировать.';
  return 'ВХОД ОШИБКА ' + r.status + ' ' + r.text.slice(0, 300);
}

function csv(x) { return '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"'; }
function pad(n) { return ('000' + n).slice(-3); }
var SAVEDOK = [];
function backup(ref) {
  var dir = HOME + '/Desktop/Reels_do_1_marta';
  APP.doShellScript('mkdir -p ' + q(dir));
  console.log('Свободно на диске: ' + APP.doShellScript("df -h ~ | awk 'NR==2{print $4}'"));
  FULL = true;
  var items = listOld(timeOf(ref) - 1);
  var lines = ['N,дата,ссылка,просмотры,лайки,комментарии,подпись,файл'], got = 0, bad = [];
  for (var i = 0; i < items.length; i++) {
    var it = items[i], d = new Date(it.taken_at * 1000).toISOString().slice(0, 10);
    var name = pad(i + 1) + '_' + d + '_' + it.code + '.mp4';
    var url = it.video_versions && it.video_versions[0] && it.video_versions[0].url;
    var ok = false;
    if (url) {
      var st = APP.doShellScript('curl -sS -L -m 300 -o ' + q(dir + '/' + name) + " -w '%{http_code}' " + q(url) + ' 2>&1 || true');
      ok = /200$/.test(st);
    }
    if (ok && Number(APP.doShellScript('stat -f %z ' + q(dir + '/' + name) + ' 2>/dev/null || echo 0')) < 10000) ok = false;
    if (ok) { got++; SAVEDOK.push(it.code); } else { bad.push(it.code); name = 'НЕ СКАЧАЛОСЬ'; }
    lines.push([i + 1, d, 'https://www.instagram.com/reel/' + it.code + '/', it.play_count || it.ig_play_count || '',
                it.like_count || '', it.comment_count || '', (it.caption && it.caption.text) || '', name].map(csv).join(','));
    console.log('[' + (i + 1) + '/' + items.length + '] ' + it.code + ' ' + (ok ? 'скачан' : 'НЕ скачан'));
    delay(1 + Math.random() * 2);
  }
  var txt = '\ufeff' + lines.join('\n');
  APP.doShellScript('cat > ' + q(dir + '/список_рилсов.csv') + ' <<' + "'__EOF__'\n" + txt + '\n__EOF__');
  APP.doShellScript('printf %s ' + q(items.map(function (x) { return x.code; }).join('\n')) + ' > ' + q(dir + '/codes.txt'));
  return 'ГОТОВО. Скачано ' + got + ' из ' + items.length + (bad.length ? '. Не скачались: ' + bad.join(' ') : '') + '. Папка на Рабочем столе: Reels_do_1_marta';
}

function del(code) {
  var pk = pkOf(code), mid = pk + '_' + UID;
  var r = req('POST', 'https://i.instagram.com/api/v1/media/' + mid + '/delete/?media_type=VIDEO',
              'media_id=' + mid + '&_uid=' + UID + '&_uuid=' + UUID + '&igtv_feed_preview=false');
  var ok = r.status === 200 && r.text.indexOf('"status":"ok"') >= 0;
  return {ok: ok, status: r.status, text: r.text.slice(0, 160)};
}
function delAll() {
  var done = 0, fails = 0;
  for (var i = 0; i < SAVEDOK.length; i++) {
    var a = del(SAVEDOK[i]);
    if (a.ok) { done++; fails = 0; } else fails++;
    console.log('удаление [' + (i + 1) + '/' + SAVEDOK.length + '] ' + SAVEDOK[i] + ' ' + (a.ok ? 'удалён' : 'ошибка ' + a.status + ' ' + a.text));
    if (a.text.indexOf('challenge') >= 0 || a.text.indexOf('login_required') >= 0) return 'СТОП удаления: Instagram просит вход. Удалено: ' + done;
    if (fails >= 5) return 'СТОП удаления: 5 ошибок подряд. Удалено: ' + done;
    delay(fails ? 120 : 20 + Math.random() * 20);
  }
  return 'Удалено: ' + done + ' из ' + SAVEDOK.length;
}

function run(argv) {
  if (argv[0] === 'all') {
    if (!SID) return 'НЕТ ВХОДА/COOKIE В БУФЕРЕ.';
    console.log(backup(argv[1]));
    console.log('--- Скачивание закончено, начинаю удалять только скачанные ---');
    return delAll();
  }
  if (argv[0] === 'backup') { if (!SID) return 'НЕТ ВХОДА/COOKIE В БУФЕРЕ.'; return backup(argv[1]); }
  if (argv[0] === 'login') return login();
  if (!SID) return 'НЕТ ВХОДА/COOKIE В БУФЕРЕ. Сначала Copy value на синем тексте cookie, потом Enter.';
  var mode = argv[0], code = argv[1];
  if (argv[2]) GOOD = Number(argv[2]);
  if (mode === 'test') {
    var a = archive(code);
    return 'РЕЗУЛЬТАТ ' + (a.ok ? 'OK' : 'ОШИБКА') + ' ' + a.status + ' ' + a.text;
  }
  if (mode === 'run') {
    var cutoff = timeOf(code) - 1;
    var todo = listOld(cutoff), fails = 0, done = 0;
    for (var i = 0; i < todo.length; i++) {
      var a = archive(todo[i]);
      if (a.ok) { done++; fails = 0; } else { fails++; }
      console.log('[' + (i + 1) + '/' + todo.length + '] ' + todo[i] + ' ' + (a.ok ? 'в архиве' : 'ошибка ' + a.status + ' ' + a.text));
      if (a.text.indexOf('challenge') >= 0 || a.text.indexOf('login_required') >= 0) return 'СТОП: Instagram просит проверку/вход. В архиве: ' + done;
      if (fails >= 5) return 'СТОП: 5 ошибок подряд, подожди пару часов и запусти снова. В архиве: ' + done;
      delay(fails ? 300 : 30 + Math.random() * 25);
    }
    return 'ГОТОВО. В архиве: ' + done + ' из ' + todo.length;
  }
  return 'usage: test CODE | run REFCODE';
}
