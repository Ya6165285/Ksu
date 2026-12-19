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

var RAW = env('IG_SID').trim();
var SID = RAW;
var m = RAW.match(/(?:^|;\s*)sessionid=([^;\s]+)/);
if (m) SID = m[1];
var UID = decodeURIComponent(SID).split(':')[0];
if (!/^\d+$/.test(UID)) SID = '';

function b64(s) {
  var t = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/', o = '', i = 0;
  while (i < s.length) {
    var a = s.charCodeAt(i++), b = s.charCodeAt(i++), c = s.charCodeAt(i++);
    var n = (a << 16) | ((b || 0) << 8) | (c || 0);
    o += t[(n >> 18) & 63] + t[(n >> 12) & 63] + (isNaN(b) ? '=' : t[(n >> 6) & 63]) + (isNaN(c) ? '=' : t[n & 63]);
  }
  return o;
}

var APP = Application.currentApplication();
APP.includeStandardAdditions = true;

function q(x) { return "'" + String(x).replace(/'/g, "'\\''") + "'"; }

function req(method, url, body) {
  var h = {
    'User-Agent': UA,
    'X-IG-App-ID': '567067343352427',
    'Accept-Language': 'ru-RU',
    'Cookie': 'sessionid=' + SID + '; ds_user_id=' + UID,
    'Authorization': 'Bearer IGT:2:' + b64(JSON.stringify({ds_user_id: UID, sessionid: decodeURIComponent(SID)})),
    'IG-U-DS-USER-ID': UID
  };
  var cmd = 'curl -sS -m 60 -X ' + method;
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

var DEV = 'android-' + (Math.random().toString(16).slice(2, 10) + Math.random().toString(16).slice(2, 10)).slice(0, 16);
function uuid() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
    var r = Math.random() * 16 | 0; return (c === 'x' ? r : (r & 3 | 8)).toString(16);
  });
}
var UUID = uuid();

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

function listOld(cutoff) {
  var out = [], maxId = '', pages = 0, total = 0;
  while (true) {
    var r = req('GET', 'https://i.instagram.com/api/v1/feed/user/' + UID + '/?count=33' + (maxId ? '&max_id=' + maxId : ''));
    if (r.status !== 200) { console.log('list error ' + r.status + ' ' + r.text.slice(0, 160)); break; }
    var j = JSON.parse(r.text);
    (j.items || []).forEach(function (it) {
      total++;
      if (it.product_type === 'clips' && it.taken_at < cutoff) out.push(it.code);
    });
    pages++;
    if (!j.more_available || !j.next_max_id) break;
    maxId = j.next_max_id;
    delay(2 + Math.random() * 2);
  }
  console.log('posts seen: ' + total + ', old reels to archive: ' + out.length);
  return out.reverse(); // oldest first
}

function run(argv) {
  if (!SID) return 'НЕТ COOKIE В БУФЕРЕ. Сначала Copy value на синем тексте cookie, потом Enter.';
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
