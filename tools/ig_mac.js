// Archive old Instagram reels from a Mac (JavaScript for Automation, no installs).
// Uses the login of the browser: env IG_SID = value of the "sessionid" cookie.
//   osascript -l JavaScript ig_mac.js test CODE      -> archive one reel, print answer
//   osascript -l JavaScript ig_mac.js run  REFCODE   -> archive every reel older than REFCODE
ObjC.import('Foundation');

var ALPHA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
var UA = 'Instagram 449.0.0.52.84 Android (34/14; 480dpi; 1344x2992; Google/google; Pixel 8 Pro; husky; husky; ru_RU; 1079242191)';

function env(k) {
  var v = $.NSProcessInfo.processInfo.environment.objectForKey(k);
  return v.isNil() ? '' : v.js;
}

var RAW = env('IG_SID').trim();
var SID = RAW;
var m = RAW.match(/(?:^|;\s*)sessionid=([^;]+)/);
if (m) SID = m[1];
var UID = decodeURIComponent(SID).split(':')[0];

function b64(s) {
  return $(s).dataUsingEncoding($.NSUTF8StringEncoding).base64EncodedStringWithOptions(0).js;
}

function req(method, url, body) {
  var r = $.NSMutableURLRequest.requestWithURL($.NSURL.URLWithString(url));
  r.HTTPMethod = method;
  r.HTTPShouldHandleCookies = false;
  r.timeoutInterval = 60;
  var h = {
    'User-Agent': UA,
    'X-IG-App-ID': '567067343352427',
    'Accept-Language': 'ru-RU',
    'Cookie': 'sessionid=' + SID + '; ds_user_id=' + UID,
    'Authorization': 'Bearer IGT:2:' + b64(JSON.stringify({ds_user_id: UID, sessionid: decodeURIComponent(SID)})),
    'IG-U-DS-USER-ID': UID
  };
  if (body) h['Content-Type'] = 'application/x-www-form-urlencoded; charset=UTF-8';
  for (var k in h) r.setValueForHTTPHeaderField(h[k], k);
  if (body) r.HTTPBody = $(body).dataUsingEncoding($.NSUTF8StringEncoding);
  var resp = Ref(), err = Ref();
  var data = $.NSURLConnection.sendSynchronousRequestReturningResponseError(r, resp, err);
  var status = (resp[0] && !resp[0].isNil()) ? resp[0].statusCode : 0;
  var text = (data && !data.isNil()) ? $.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding).js : '';
  return {status: status, text: text || ''};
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

function archive(code) {
  var pk = pkOf(code);
  var r = req('POST', 'https://i.instagram.com/api/v1/media/' + pk + '_' + UID + '/only_me/',
              'media_id=' + pk + '_' + UID + '&_uid=' + UID + '&_uuid=' + UID);
  var ok = r.status === 200 && r.text.indexOf('"status":"ok"') >= 0;
  return {ok: ok, status: r.status, text: r.text.slice(0, 160)};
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
  if (!SID) return 'Нет IG_SID (sessionid). Запусти команду заново и вставь sessionid.';
  var mode = argv[0], code = argv[1];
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
