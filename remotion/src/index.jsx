// Reel template: word-by-word mixed-script captions, typing SFX, zooms, text behind the subject,
// photo cards, title / pin / stars graphics, flashes and ducked BGM.
// Everything per-video lives in two files next to this one:
//   data.json   -> caption blocks on the CUT timeline (made by scripts/make_data.py) + matte frame ranges
//   config.json -> shots, cuts, graphics, sounds, fonts (copy config.example.json and edit)
import React, {useEffect, useState} from 'react';
import {
  registerRoot, Composition, AbsoluteFill, OffthreadVideo, Audio, Sequence,
  staticFile, Img, getInputProps, useCurrentFrame, useVideoConfig, interpolate, Easing, delayRender, continueRender,
} from 'remotion';
import DATA from './data.json';
import CFG0 from './config.json';
import PEAKS from './sfx_peaks.json';

// --props '{"fonts":{...},"palette":[...]}' overrides config.json (used by scripts/preview_options.py)
const CFG = {...CFG0, ...getInputProps()};
const FPS = CFG.fps || 30;
const DUR = DATA.dur;
const BLOCKS = DATA.blocks;
const PALETTE = CFG.palette || ['#FFD23F', '#2E9BFF', '#FF6B9E', '#3DFF8A', '#FF8A1F'];
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};

// ---------- fonts: Latin file first in each stack, CSS falls back per glyph to the Devanagari file ----------
const F = CFG.fonts;
const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const faces = [
      new FontFace('SmLat', `url(${staticFile(F.smallLatin)})`, {weight: '100 900'}),
      new FontFace('SmDev', `url(${staticFile(F.smallDevanagari)})`, {weight: '100 900'}),
      new FontFace('BigLat', `url(${staticFile(F.bigLatin)})`, {weight: '100 900'}),
      new FontFace('BigDev', `url(${staticFile(F.bigDevanagari)})`, {weight: '100 900'}),
    ];
    Promise.all(faces.map((f) => f.load())).then((loaded) => {
      loaded.forEach((f) => document.fonts.add(f));
      continueRender(handle);
    });
  }, [handle]);
};
const SM = "'SmLat', 'SmDev'";
const BIG = "'BigLat', 'BigDev'";

// ---------- shots ----------
const SHOTS = CFG.shots;
const shotAt = (t) => SHOTS.find((s) => t >= s.a && t < s.b) || SHOTS[0];

// ---------- zoom: flips 1.00 / punch at shot changes, jump cuts and phrase starts >= 2 s apart ----------
const CUTS = CFG.cuts || [];
const Z = {punchIn: CFG.punchIn ?? 1.12, push: 0.035, heroPulse: 0.07, kenBurns: 0.08, ...(CFG.zoom || {})}; // presets.json zoomStyles
const PUNCH = Z.punchIn;
const inBroll = (t) => SHOTS.some((s) => s.broll && t >= s.a && t < s.b);
const CHANGES = (() => {
  const pts = [...CUTS, ...BLOCKS.map((b) => b.words[0].s)].filter((x) => !inBroll(x)).sort((x, y) => x - y);
  const out = [0];
  for (const p of pts) if (CUTS.includes(p) ? p - out[out.length - 1] > 0.3 : p - out[out.length - 1] >= 2.0) out.push(p);
  return out;
})();
const zoomAt = (t) => {
  const s = shotAt(t);
  if (s.broll) return interpolate(t, [s.a, s.b], [1.0, 1.0 + Z.kenBurns]); // Ken Burns on B-roll
  let i = 0;
  while (i + 1 < CHANGES.length && t >= CHANGES[i + 1]) i++;
  const a = CHANGES[i], b = CHANGES[i + 1] ?? DUR;
  let z = (i % 2 === 0 ? 1.0 : PUNCH) + interpolate(t, [a, b], [0, Z.push]); // slow push inside each take
  for (const bl of BLOCKS) for (const w of bl.words) {
    if (w.h) z += Z.heroPulse * interpolate(t - w.s, [0, 0.12, 0.45], [0, 1, 0], {...clamp, easing: Easing.out(Easing.quad)});
  }
  return z;
};

// ---------- captions ----------
const isDev = (s) => /[ऀ-ॿ]/.test(s);
const colorOf = (() => {
  const map = new Map(); let k = 0;
  for (const b of BLOCKS) for (const w of b.words) if (w.k) map.set(w, PALETTE[(k++) % PALETTE.length]);
  return (w) => map.get(w) || '#fff';
})();
const Word = ({w, color, t}) => {
  const age = t - w.s;
  const dur = w.k ? 0.2 : 0.14;
  const p = Math.min(1, Math.max(0, age / dur));
  const scale = w.k ? interpolate(age, [0, 0.13, 0.2], [0.6, 1.08, 1.0], clamp) : interpolate(p, [0, 1], [0.85, 1]);
  const base = {display: 'inline-block', opacity: p, transform: `scale(${scale})`, filter: `blur(${interpolate(p, [0, 1], [6, 0])}px)`,
    margin: '0 12px', lineHeight: 1.2, whiteSpace: 'nowrap'};
  if (w.k) {
    const len = w.t.length;
    const fit = len > 14 ? 0.62 : len > 10 ? 0.78 : 1;
    return (
      <span style={{...base, display: 'block', fontFamily: BIG, fontWeight: 800, fontSize: (isDev(w.t) ? 150 : 140) * fit, color,
        letterSpacing: isDev(w.t) ? 0 : 2, textTransform: 'uppercase', WebkitTextStroke: '3px rgba(0,0,0,0.35)',
        textShadow: `0 0 26px ${color}88, 0 5px 12px rgba(0,0,0,0.6)`}}>{w.t}</span>
    );
  }
  return (
    <span style={{...base, fontFamily: SM, fontWeight: 700, fontSize: 64, color: '#fff',
      textShadow: '0 3px 8px rgba(0,0,0,0.65), 0 0 2px rgba(0,0,0,0.6)'}}>{w.t}</span>
  );
};
const activeHero = (t) => {
  for (const b of BLOCKS) for (const w of b.words) if (w.h && t >= w.s && t < b.end) return {w, end: b.end};
  return null;
};
const Captions = ({t}) => (
  <AbsoluteFill>
    {BLOCKS.map((b, bi) => {
      if (t < b.words[0].s || t >= b.end) return null;
      const fade = interpolate(t, [b.end - 0.15, b.end], [1, 0], clamp);
      return (
        <div key={bi} style={{position: 'absolute', top: `${shotAt(t).capTop}%`, left: 50, right: 50, opacity: fade,
          display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignItems: 'center'}}>
          {b.words.filter((w) => t >= w.s && !w.h).map((w, i) => <Word key={i} w={w} color={colorOf(w)} t={t} />)}
        </div>
      );
    })}
  </AbsoluteFill>
);
const Hero = ({t}) => { // drawn inside the zoomed layer, under the person cutout
  const h = activeHero(t);
  if (!h) return null;
  const color = colorOf(h.w);
  const age = t - h.w.s;
  const scale = interpolate(age, [0, 0.1, 0.18], [0.6, 1.07, 1.0], clamp);
  const o = Math.min(interpolate(age, [0, 0.1], [0, 1], {extrapolateRight: 'clamp'}), interpolate(t, [h.end - 0.12, h.end], [1, 0], clamp));
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: shotAt(t).heroY - 160, height: 320, display: 'flex',
      justifyContent: 'center', alignItems: 'center', opacity: o}}>
      <span style={{fontFamily: BIG, fontWeight: 800, fontSize: isDev(h.w.t) ? 260 : 240, color, transform: `scale(${scale})`, whiteSpace: 'nowrap',
        textTransform: 'uppercase', textShadow: `0 0 34px ${color}aa, 0 6px 16px rgba(0,0,0,0.5)`}}>{h.w.t}</span>
    </div>
  );
};
const MATTE = DATA.matte || [];
const Matte = ({frame}) => {
  if (!MATTE.some(([a, b]) => frame >= a && frame <= b)) return null;
  return <Img src={staticFile(`matte/f_${String(frame).padStart(5, '0')}.png`)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%'}} />;
};

// ---------- photo cards (crops of your own footage) ----------
const CARDS = CFG.cards || [];
const Card = ({t}) => {
  const d = CARDS.find(([, a, b]) => t >= a && t < b);
  if (!d) return null;
  const [file, a, b] = d;
  const age = t - a;
  return (
    <div style={{position: 'absolute', top: '4%', left: 0, right: 0, display: 'flex', justifyContent: 'center',
      opacity: interpolate(t, [b - 0.08, b], [1, 0], clamp)}}>
      <Img src={staticFile(`cards/${file}`)} style={{width: 320, borderRadius: 30, border: '7px solid #fff', boxShadow: '0 16px 44px rgba(0,0,0,0.6)',
        transform: `scale(${interpolate(age, [0, 0.1, 0.17], [0.5, 1.06, 1], clamp)}) rotate(${interpolate(age, [0, 0.17], [-10, -4], {extrapolateRight: 'clamp'})}deg)`}} />
    </div>
  );
};

// ---------- motion graphics ----------
const pop = (age, d = 0.16) => interpolate(age, [0, d * 0.6, d], [0.4, 1.08, 1], clamp);
const TitleCard = ({t}) => {
  const c = CFG.title; if (!c || t < c.a || t >= c.b) return null;
  const age = t - c.a;
  const y2 = interpolate(age, [0.12, 0.3], [60, 0], {...clamp, easing: Easing.out(Easing.back(2))});
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', flexDirection: 'column', opacity: interpolate(t, [c.b - 0.15, c.b], [1, 0], clamp)}}>
      <div style={{fontFamily: BIG, fontWeight: 800, fontSize: 210, color: c.color || '#FFD23F', transform: `scale(${pop(age)})`, letterSpacing: 6,
        textShadow: `0 0 40px ${(c.color || '#FFD23F')}88, 0 8px 18px rgba(0,0,0,0.6)`, WebkitTextStroke: '4px rgba(0,0,0,0.3)'}}>{c.line1}</div>
      {c.line2 && <div style={{fontFamily: BIG, fontWeight: 800, fontSize: 190, color: '#fff', marginTop: -40, opacity: interpolate(age, [0.12, 0.22], [0, 1], clamp),
        transform: `translateY(${y2}px)`, textShadow: '0 8px 18px rgba(0,0,0,0.65)'}}>{c.line2}</div>}
    </AbsoluteFill>
  );
};
const Pin = ({t}) => {
  const c = CFG.pin; if (!c || t < c.a || t >= c.b) return null;
  const x = interpolate(t - c.a, [0, 0.25], [-500, 0], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  return (
    <div style={{position: 'absolute', top: `${c.top || 84}%`, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: interpolate(t, [c.b - 0.2, c.b], [1, 0], clamp)}}>
      <div style={{transform: `translateX(${x}px)`, display: 'flex', alignItems: 'center', gap: 16, background: 'rgba(255,255,255,0.95)',
        borderRadius: 60, padding: '16px 34px 16px 22px', boxShadow: '0 10px 30px rgba(0,0,0,0.45)'}}>
        <svg width="54" height="54" viewBox="0 0 24 24"><path fill="#FF4D4D" d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>
        <span style={{fontFamily: SM, fontWeight: 800, fontSize: 44, color: '#111', letterSpacing: 1}}>{c.text}</span>
      </div>
    </div>
  );
};
const Stars = ({t}) => {
  const c = CFG.stars; if (!c || t < c.a || t >= c.b) return null;
  return (
    <div style={{position: 'absolute', top: '5%', left: 0, right: 0, display: 'flex', justifyContent: 'center', gap: 14, opacity: interpolate(t, [c.b - 0.15, c.b], [1, 0], clamp)}}>
      {[0, 1, 2, 3, 4].map((i) => {
        const age = t - c.a - i * 0.09;
        if (age < 0) return <div key={i} style={{width: 110}} />;
        return (
          <svg key={i} width="110" height="110" viewBox="0 0 24 24" style={{transform: `scale(${pop(age, 0.18)}) rotate(${interpolate(age, [0, 0.18], [-40, 0], {extrapolateRight: 'clamp'})}deg)`,
            filter: 'drop-shadow(0 0 14px #FFD23Faa) drop-shadow(0 4px 6px rgba(0,0,0,0.5))'}}>
            <path fill="#FFD23F" stroke="#fff" strokeWidth="0.8" d="M12 2l2.9 6.6 7.1.6-5.4 4.7 1.6 7L12 17.3 5.8 20.9l1.6-7L2 9.2l7.1-.6z"/>
          </svg>
        );
      })}
    </div>
  );
};
const Flash = ({type, at, t}) => {
  const d = t - at;
  if (type === 'white') {
    const o = interpolate(d, [-0.1, 0, 0.1], [0, 0.85, 0], clamp);
    return o > 0 ? <AbsoluteFill style={{background: '#fff', opacity: o}} /> : null;
  }
  const o = interpolate(d, [-0.17, 0, 0.17], [0, 0.75, 0], clamp);
  if (o <= 0) return null;
  const x = interpolate(d, [-0.17, 0.17], [-20, 120]);
  return <AbsoluteFill style={{opacity: o, mixBlendMode: 'screen',
    background: `radial-gradient(circle at ${x}% 40%, rgba(255,170,90,1) 0%, rgba(255,90,120,0.8) 35%, rgba(255,60,0,0) 75%)`}} />;
};

// ---------- sound: every level below is the TARGET PEAK in dBFS (file peaks come from sfx_peaks.json) ----------
const db = (d) => Math.pow(10, d / 20);
const at = (n, peak) => db(peak - (PEAKS[n] ?? 0));
const S = CFG.sound || {};
const SFX = (() => {
  const out = []; let small = 0, k2 = 0, key = 0;
  const quietAfter = S.singleKeyAfter ?? 1e9; // one keystroke per word after this time (busy endings)
  // caption sound packs: [small-word sounds], [keyword sounds], hero sound
  const PACKS = {
    typing: [['key1', 'key2', 'key3', 'key4'], ['type_hard'], 'type_hard'],
    pops: [['click_tone', 'click_box'], ['pop_dry', 'pop_long'], 'pop_hard'],
    bubbles: [['click_bubble'], ['pop_bubble'], 'pop_hard'],
    clicks: [['click_tone', 'click_box'], ['click_tech'], 'pop_hard'],
    keywords: [[], ['pop_dry', 'pop_long'], 'pop_hard'],
    none: [[], [], null],
  };
  const [smallS, keyS, heroS] = PACKS[S.captionPack || 'typing'];
  for (const b of BLOCKS) for (const w of b.words) {
    if (w.h) { if (heroS) out.push([heroS, w.s, at(heroS, S.heroDb ?? -14)]); if (S.sfx !== 'none') out.push(['whoosh_fast', w.s - 0.5, at('whoosh_fast', -18)]); }
    else if (w.k) { if (keyS.length) { const n = keyS[(key++) % keyS.length]; out.push([n, w.s - 0.01, at(n, S.keywordDb ?? -17)]); } }
    else if (smallS.length) {
      const a = smallS[(small++) % smallS.length];
      out.push([a, w.s, at(a, S.keyDb ?? -22)]);
      if (S.captionPack === 'typing' || !S.captionPack) {
        const b2 = ['key4', 'key3', 'key1', 'key2'][k2++ % 4];
        if (w.s < quietAfter) out.push([b2, w.s + 0.055, at(b2, (S.keyDb ?? -22) - 3)]);
      }
    }
  }
  if (S.sfx === 'none') return out.map(([n, s, v]) => [`sfx/${n}.wav`, Math.max(0, s), v]);
  for (const [type, t] of CFG.flashes || []) out.push(type === 'white' ? ['whoosh_fast', t - 0.5, at('whoosh_fast', -15)] : ['whoosh_air', t - 0.62, at('whoosh_air', -16)]);
  if (CFG.title) out.push(['trailer_whoosh_impact', CFG.title.a - 0.3, at('trailer_whoosh_impact', -12)]);
  if (S.sfx === 'light') return out.map(([n, s, v]) => [`sfx/${n}.wav`, Math.max(0, s), v]);
  if (CFG.pin) out.push(['whoosh_fast', CFG.pin.a, at('whoosh_fast', -20)]);
  for (const t of CFG.shutters || []) out.push(['camera_shutter', t - 0.02, at('camera_shutter', -16)]);
  for (const c of CARDS) out.push(['pop_bubble', c[1] - 0.1, at('pop_bubble', -13)]);
  if (CFG.stars) { for (let i = 0; i < 5; i++) out.push(['coin', CFG.stars.a + i * 0.09, at('coin', -19)]); out.push(['sparkle', CFG.stars.a, at('sparkle', -16)]); }
  for (const [n, t, peak] of CFG.extraSfx || []) out.push([n, t, at(n, peak)]);
  return out.map(([n, s, v]) => [`sfx/${n}.wav`, Math.max(0, s), v]);
})();
const speaking = (t) => BLOCKS.some((b) => t >= b.words[0].s - 0.1 && t < b.end);
const bgmVol = (f) => {
  const t = f / FPS;
  let v = db(S.bgmDb ?? -18) * interpolate(t, [0, 0.5], [0, 1], {extrapolateRight: 'clamp'}) * interpolate(t, [DUR - 1.5, DUR], [1, 0], clamp);
  for (const [a, b] of S.bgmOff || []) v *= interpolate(t, [a - 0.3, a, b, b + 0.4], [1, 0, 0, 1], clamp); // e.g. B-roll that has its own music
  return v * (speaking(t) ? db(S.duckDb ?? -5) : 1);
};

// ---------- composition ----------
const Edit = () => {
  useFonts();
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const t = frame / FPS;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{transform: `scale(${zoomAt(t)})`, transformOrigin: `50% ${shotAt(t).originY}%`}}>
        <OffthreadVideo src={staticFile(CFG.video || 'cut.mov')} />
        <Hero t={t} />
        <Matte frame={frame} />
      </AbsoluteFill>
      <Card t={t} />
      <Captions t={t} />
      <TitleCard t={t} />
      <Pin t={t} />
      <Stars t={t} />
      {(CFG.flashes || []).map(([type, a], i) => <Flash key={i} type={type} at={a} t={t} />)}
      {CFG.bgm && <Audio src={staticFile(CFG.bgm)} volume={bgmVol} />}
      {SFX.map(([f, a, v], i) => (
        <Sequence key={i} from={Math.round(a * FPS)} durationInFrames={Math.max(1, durationInFrames - Math.round(a * FPS))}>
          <Audio src={staticFile(f)} volume={v} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
registerRoot(() => (
  <Composition id="Draft" component={Edit} durationInFrames={Math.floor(DUR * FPS)} fps={FPS} width={1080} height={1920} />
));
