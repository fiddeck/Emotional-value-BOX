// 情绪识别：与 core/emotion.py 同一套规则（词表由 data.js 注入），
// 保证小程序端与检测入口对同一句话给出同一结论。
var DATA = require('./data.js');

var CRISIS_RE = new RegExp(DATA.CRISIS_WORDS.join('|'));

function hitScore(text, words) {
  var hits = [];
  for (var i = 0; i < words.length; i++) {
    if (text.indexOf(words[i]) >= 0) hits.push(words[i]);
  }
  return { n: hits.length, hits: hits };
}

function grade(valence, intensity, label, severeFlag) {
  if (label === '开心' && valence > 0.35) return { level: 'good', name: '状态不错' };
  if (severeFlag || intensity >= 5 || valence <= -0.72) return { level: 'severe', name: '重度内耗' };
  if (intensity >= 3 || valence <= -0.5) return { level: 'moderate', name: '中度低落' };
  return { level: 'mild', name: '轻度郁闷' };
}

function levelPriceBand(level) {
  for (var i = 0; i < DATA.LEVEL_RULES.length; i++) {
    if (DATA.LEVEL_RULES[i][0] === level) return DATA.LEVEL_RULES[i][2];
  }
  return [0, 60];
}

function detect(text) {
  var t = (text || '').trim();
  if (!t) {
    return { label: '平静', valence: -0.1, arousal: 0.2, intensity: 1,
             level: 'mild', levelName: '轻度郁闷', crisis: false, severeMarker: false,
             matches: [], reason: '还没有听到你的心情' };
  }

  if (CRISIS_RE.test(t)) {
    return { label: '危机', valence: -0.95, arousal: 0.6, intensity: 5,
             level: 'crisis', levelName: '危机状态', crisis: true, severeMarker: true,
             matches: [t.match(CRISIS_RE)[0]], reason: '命中自伤风险词，触发危机干预' };
  }

  // 否定短语先翻转，避免"不开心"被算成"开心"
  var flip = [];
  var key;
  for (key in DATA.NEGATED) {
    if (t.indexOf(key) >= 0) flip.push(DATA.NEGATED[key]);
    t = t.split(key).join(' ' + DATA.NEGATED[key] + ' ');
  }

  var scored = [];
  for (var family in DATA.FAMILIES) {
    var f = DATA.FAMILIES[family];
    var s = hitScore(t, f.words);
    if (s.n) scored.push({ score: s.n + (flip.indexOf(family) >= 0 ? 0.8 : 0), family: family, hits: s.hits });
  }
  scored.sort(function (a, b) { return b.score - a.score; });

  if (!scored.length) {
    return { label: '平静', valence: -0.1, arousal: 0.2, intensity: 1,
             level: 'mild', levelName: '轻度郁闷', crisis: false, severeMarker: false,
             matches: [], reason: '没有命中情绪词，按轻度处理' };
  }

  var top = scored[0];
  var base = DATA.FAMILIES[top.family];
  var intensity = 2;
  var hasIntensifier = DATA.INTENSIFIERS.some(function (w) { return t.indexOf(w) >= 0; });
  if (hasIntensifier) intensity += 1;
  if (/[!！]{2,}|[?？]{2,}|[。.]{3,}/.test(t) || t.indexOf('啊啊') >= 0) intensity += 1;
  if (scored.length >= 3) intensity += 1;
  if (top.score >= 3) intensity += 1;
  if (DATA.CHRONIC.some(function (w) { return t.indexOf(w) >= 0; })) intensity += 1;
  if (DATA.SOFTENERS.some(function (w) { return t.indexOf(w) >= 0; })) intensity -= 1;
  var severeFlag = DATA.SEVERE_MARKERS.some(function (w) { return t.indexOf(w) >= 0; });
  if (severeFlag && intensity < 4) intensity = 4;
  intensity = Math.max(1, Math.min(5, intensity));

  var total = 0;
  var valSum = 0;
  var aroSum = 0;
  for (var i = 0; i < scored.length; i++) {
    var fam = DATA.FAMILIES[scored[i].family];
    total += scored[i].score;
    valSum += fam.valence * scored[i].score;
    aroSum += fam.arousal * scored[i].score;
  }
  var valence = valSum / total;
  var arousal = aroSum / total;
  var g = grade(valence, intensity, top.family, severeFlag);

  return {
    label: top.family,
    valence: Math.round(valence * 100) / 100,
    arousal: Math.round(arousal * 100) / 100,
    intensity: intensity,
    level: g.level,
    levelName: g.name,
    crisis: false,
    severeMarker: severeFlag,
    matches: top.hits.slice(0, 6),
    reason: '命中「' + top.hits.slice(0, 4).join('、') + '」等 ' + top.score + ' 个情绪词'
  };
}

module.exports = { detect: detect, grade: grade, levelPriceBand: levelPriceBand };
