#!/usr/bin/env python3
"""Claude Wrapped: turn a Claude data export into a swipeable year recap.

Meant to be run by Claude inside a chat (see README), but works anywhere
with Python 3.9+:

    python3 claude-wrapped.py export.zip --name Alex --year 2026

Writes my-claude-wrapped.html. An optional wrapped_config.json in the same
folder adds your own highlights, for example:

    {"name": "Alex",
     "extra_stats": [{"value": "3", "label": "side projects"},
                     {"value": "40+", "label": "recipes tested"}],
     "highlight": {"kicker": "Your year in one sentence:",
                   "title": "You shipped 3 side projects.",
                   "chips": ["Recipe app", "Budget tracker"],
                   "text": "From first idea to live, built with Claude."}}

extra_stats: up to two numbers for the summary card. highlight: an extra
card after the summary; leave it out if there is nothing to show. The page has a button that saves every card as a 1080x1920
Instagram story image with the safe zone kept clear.
"""
import argparse
import json
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_conversations(path: Path):
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith("conversations.json"))
            return json.loads(z.read(name))
    return json.loads(path.read_text(encoding="utf-8"))


def parse_time(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return None


def message_text(msg):
    parts = msg.get("content") or []
    text = "".join(p.get("text") or "" for p in parts if isinstance(p, dict))
    return text or msg.get("text") or ""


def human_tokens(n):
    if n >= 1e9:
        return f"≈ {n / 1e9:.1f}B"
    if n >= 1e6:
        return f"≈ {round(n / 1e6):,}M"
    if n >= 1e3:
        return f"≈ {round(n / 1e3):,}K"
    return f"≈ {int(n)}"


def build_stats(convos, name, year):
    if year:
        convos = [c for c in convos if (parse_time(c.get("created_at")) or datetime.min).year == year]
    if not convos:
        raise SystemExit("No conversations found for that year.")

    starts = [t for t in (parse_time(c.get("created_at")) for c in convos) if t]
    days = Counter(t.date() for t in starts)
    months = Counter((t.year, t.month) for t in starts)
    hours = Counter(t.hour for t in starts)
    weekdays = Counter(t.weekday() for t in starts)

    human = assistant = h_chars = a_chars = read_chars = 0
    longest = {"name": "", "msgs": 0}
    for c in convos:
        msgs = c.get("chat_messages") or []
        context = 0
        for m in msgs:
            size = len(message_text(m))
            if m.get("sender") == "human":
                human += 1
                h_chars += size
            else:
                assistant += 1
                a_chars += size
                read_chars += context  # Claude re-reads the chat so far for each reply
            context += size
        if len(msgs) > longest["msgs"]:
            longest = {"name": c.get("name") or "Untitled", "msgs": len(msgs)}

    best_day, best_day_n = days.most_common(1)[0]
    (by, bm), best_month_n = months.most_common(1)[0]
    ordered_weekdays = [d for d, _ in weekdays.most_common()]
    quiet = min(range(7), key=lambda d: weekdays.get(d, 0))

    return {
        "name": name or "Your",
        "year": year or max(t.year for t in starts),
        "chats": len(convos),
        "replies": assistant,
        "messages": human,
        "ratio": round(a_chars / h_chars) if h_chars else 0,
        "active_days": len(days),
        "first": f"{min(starts):%B} {min(starts).day}",
        "longest": longest,
        "busiest_day": {"date": f"{best_day:%B} {best_day.day}", "chats": best_day_n},
        "busiest_month": {"name": datetime(by, bm, 1).strftime("%B"), "chats": best_month_n},
        "hours": [hours.get(h, 0) for h in range(24)],
        "top_weekday": WEEKDAYS[ordered_weekdays[0]],
        "quiet_weekday": WEEKDAYS[quiet],
        # About 4 characters per token. Only the text of the chats is counted
        # (no system prompts, files or tool steps), so the real number is higher.
        "tokens_read": human_tokens(read_chars / 4),
        "tokens_written": human_tokens(a_chars / 4),
        "extra_stats": [],
        "highlight": None,
    }


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude Wrapped</title>
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@500;700;900&display=swap" rel="stylesheet">
<style>
:root{color-scheme:dark;--ink:#141019;--coral:#ff4f2e;--lime:#c6f432;--pink:#ff8fd1;--blue:#2f5bff;--yellow:#ffd23f;--cream:#fff7ec}
*{box-sizing:border-box;min-width:0}
html,body{height:100%;margin:0}
body{background:#0b0a0f;color:var(--cream);font:500 16px/1.45 Figtree,system-ui,sans-serif;display:grid;place-items:center;overflow:hidden}
.phone{position:relative;width:min(100vw,calc(100svh*0.5625));height:min(100svh,920px);overflow:hidden}
.deck{display:flex;height:100%;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}
.deck::-webkit-scrollbar{display:none}
.card{flex:0 0 100%;height:100%;scroll-snap-align:start;position:relative;overflow:hidden;padding:72px 24px 88px;display:flex;flex-direction:column;justify-content:center;gap:14px}
.card>*{position:relative;z-index:1}
.blob{position:absolute;z-index:0;pointer-events:none}
h1,h2{font-weight:900;letter-spacing:-.03em;line-height:1.02;margin:0;text-wrap:balance}
h1{font-size:clamp(40px,11vw,60px)}
h2{font-size:clamp(30px,8.4vw,44px)}
.big{font-weight:900;font-size:clamp(80px,27vw,150px);line-height:.85;letter-spacing:-.05em;margin:0}
p{margin:0;font-size:17px}
.small{font-size:14px;opacity:.8}
.dark{color:var(--ink)}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 14px}
.grid b{display:block;font-weight:900;font-size:clamp(26px,7.6vw,36px);letter-spacing:-.03em;line-height:1.05}
.grid span{font-size:14px;font-weight:700;opacity:.85}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{border:2px solid currentColor;border-radius:99px;padding:6px 14px;font-weight:700;font-size:15px}
.hours{display:grid;grid-template-columns:repeat(24,minmax(0,1fr));align-items:end;gap:2px;height:150px}
.hours i{display:block;background:var(--coral);border-radius:2px 2px 0 0;opacity:.35}
.hours i.n{opacity:1}
.axis{display:flex;justify-content:space-between;font-size:13px;font-weight:700}
.bar{position:absolute;top:14px;left:12px;right:12px;display:flex;gap:4px;z-index:5}
.bar span{flex:1;height:3px;border-radius:2px;background:#ffffff4d}
.bar span.done{background:#fff}
.head{position:absolute;top:26px;left:16px;right:16px;display:flex;justify-content:space-between;z-index:5;font-weight:900;font-size:15px}
.nav{position:absolute;bottom:18px;left:16px;right:16px;display:flex;justify-content:space-between;z-index:5}
.nav button{all:unset;cursor:pointer;width:48px;height:48px;border-radius:50%;display:grid;place-items:center;background:#0006;color:#fff;font:900 22px Figtree,sans-serif}
.nav button:focus-visible{outline:3px solid #fff;outline-offset:2px}
.nav button[disabled]{opacity:.25;cursor:default}
.save{all:unset;cursor:pointer;height:48px;padding:0 18px;border-radius:99px;background:#fff;color:#141019;font:900 15px Figtree,sans-serif;display:grid;place-items:center}
.save:focus-visible{outline:3px solid #fff;outline-offset:2px}
.shot{flex:none!important;width:360px!important;height:640px!important;padding:90px 24px 114px!important}
.shot h1{font-size:46px}
.shot .grid{gap:12px 14px}
.shot .grid b{font-size:30px}
.shot .rise{opacity:1!important;transform:none!important;transition:none!important}
#shots{position:fixed;inset:0;z-index:20;background:#0b0a0f;overflow-y:auto;padding:20px 16px 40px;display:none}
#shots.open{display:block}
#shots p{max-width:520px;margin:0 auto 14px}
#shots .imgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:12px;max-width:820px;margin:0 auto}
#shots img{width:100%;border-radius:10px;display:block}
.rise{opacity:0;transform:translateY(18px);transition:opacity .6s,transform .6s cubic-bezier(.2,.8,.2,1)}
.on .rise{opacity:1;transform:none}
@media(prefers-reduced-motion:reduce){.rise{transition:none;opacity:1;transform:none}}
</style>
</head>
<body>
<div class="phone">
  <div class="bar" id="bar"></div>
  <div class="head"><span>Claude Wrapped</span><span id="count"></span></div>
  <div class="deck" id="deck"></div>
  <div class="nav"><button id="prev" aria-label="Back">‹</button><button class="save" id="save">Save story images</button><button id="next" aria-label="Next">›</button></div>
</div>
<div id="shots"><p><b>Your story images (1080 × 1920, Instagram safe zone included).</b></p><p class="small">Phone: press and hold an image, then “Save to Photos”. Computer: right-click, then “Save image as”.</p><div class="imgs" id="imgs"></div><p style="margin-top:18px"><button class="save" id="closeShots">Back to my Wrapped</button></p></div>
<script>
{
// The script wrapped.py replaces the line below with your numbers.
const S = /*STATS*/{"name":"Your","year":2026,"chats":120,"replies":1500,"messages":1480,"ratio":25,"active_days":70,"first":"April 8","longest":{"name":"Example chat","msgs":180},"busiest_day":{"date":"November 19","chats":13},"busiest_month":{"name":"November","chats":60},"hours":[3,1,0,0,0,0,0,1,2,6,9,9,8,11,6,12,5,6,3,1,7,15,14,10],"top_weekday":"Tuesday","quiet_weekday":"Saturday","tokens_read":"≈ 80M","tokens_written":"≈ 2M","extra_stats":[],"highlight":null}/*END*/;

const esc = v => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = n => typeof n === 'number' ? n.toLocaleString('en-US') : esc(n);
const peak = S.hours.indexOf(Math.max(...S.hours));
const owl = peak >= 20 || peak < 4, bird = peak >= 4 && peak < 10;
const hourName = h => h === 0 ? '12 am' : h < 12 ? h + ' am' : h === 12 ? '12 pm' : (h - 12) + ' pm';
const owner = S.name === 'Your' ? 'Your' : esc(S.name) + "'s";

const cards = [];

// 1 · Summary first, so a quick tap-through still shows everything
const grid = [[S.chats,'chats'],[S.replies,'replies from Claude'],[S.active_days,'days with Claude'],[S.tokens_read,'tokens read, estimated']]
  .concat((S.extra_stats||[]).map(x=>[x.value,x.label])).slice(0,6);
cards.push(`<section class="card" style="background:var(--ink)">
  <svg class="blob" style="left:-30%;top:-14%;width:90%" viewBox="0 0 200 200"><circle cx="100" cy="100" r="90" fill="var(--coral)"/></svg>
  <h1 class="rise" style="margin-top:auto">${owner} Claude Wrapped ${esc(S.year)}</h1>
  <div class="grid rise" style="color:var(--lime)">${grid.map(([v,l])=>`<div><b>${fmt(v)}</b><span style="color:var(--cream)">${esc(l)}</span></div>`).join('')}</div>
  <p class="rise small">Since ${esc(S.first)}.</p></section>`);

// 2 · Optional highlight from wrapped_config.json
if (S.highlight) {
  const h = S.highlight;
  cards.push(`<section class="card dark" style="background:var(--pink)">
    <p class="rise">${esc(h.kicker||'Your year in one sentence:')}</p>
    <h1 class="rise">${esc(h.title)}</h1>
    ${h.chips?`<div class="chips rise">${h.chips.map(c=>`<span class="chip">${esc(c)}</span>`).join('')}</div>`:''}
    ${h.text?`<p class="rise">${esc(h.text)}</p>`:''}</section>`);
}

// 3 · Talk
cards.push(`<section class="card dark" style="background:var(--coral)">
  <svg class="blob" style="right:-26%;top:-6%;width:95%" viewBox="0 0 200 200"><circle cx="100" cy="100" r="92" fill="var(--yellow)"/><rect x="40" y="60" width="96" height="62" rx="20" fill="var(--cream)"/><path d="M64 120 L56 146 L88 120Z" fill="var(--cream)"/></svg>
  <p class="rise" style="margin-top:auto">We talked a lot:</p>
  <p class="big rise">${fmt(S.replies)}</p>
  <h2 class="rise">replies from Claude.</h2>
  <p class="rise">To <b>${fmt(S.messages)} messages</b> from you. Claude wrote <b>${fmt(S.ratio)}× more text</b> than you.</p>
  <p class="rise small">Longest chat: ${fmt(S.longest.msgs)} messages in “${esc(S.longest.name)}”.</p></section>`);

// 4 · Turbo month
cards.push(`<section class="card dark" style="background:var(--lime)">
  <p class="rise">Your turbo month</p>
  <h1 class="rise">${esc(S.busiest_month.name)}</h1>
  <p class="rise"><b>${fmt(S.busiest_month.chats)} chats</b> in one month.</p>
  <p class="rise">Record day: <b>${esc(S.busiest_day.date)}</b> with ${fmt(S.busiest_day.chats)} chats.</p></section>`);

// 5 · Tokens
cards.push(`<section class="card" style="background:var(--blue)">
  <p class="rise">And how many tokens?</p>
  <p class="big rise" style="color:var(--yellow);font-size:clamp(64px,22vw,120px)">${esc(S.tokens_read)}</p>
  <h2 class="rise">tokens read by Claude.</h2>
  <p class="rise">Claude re-reads the whole chat for every reply. It wrote about <b>${esc(S.tokens_written)}</b> itself.</p>
  <p class="rise small">Rough estimate from the text in your chats.</p></section>`);

// 6 · Night owl, early bird or 9-to-5
cards.push(`<section class="card" style="background:var(--ink)">
  <p class="rise">One last thing:</p>
  <h2 class="rise">${owl?"You're a night owl.":bird?"You're an early bird.":"You're a daytime grinder."}</h2>
  <p class="rise">Your peak hour is <b style="color:var(--coral)">${hourName(peak)}</b>.</p>
  <div class="rise"><div class="hours">${S.hours.map((n,h)=>`<i class="${h===peak||h===(peak+23)%24||h===(peak+1)%24?'n':''}" style="height:${Math.max(n/Math.max(...S.hours,1)*100,2)}%"></i>`).join('')}</div>
  <div class="axis"><span>12am</span><span>6am</span><span>12pm</span><span>6pm</span><span>11pm</span></div></div>
  <p class="rise small">Your strongest day is ${esc(S.top_weekday)}. On ${esc(S.quiet_weekday)}s you're off duty.</p>
  <p class="rise" style="margin-top:6px;padding-top:12px;border-top:2px solid #ffffff33">Make your own Wrapped:<br><b style="color:var(--lime);white-space:nowrap">github.com/Knispolowitz/</b><br><b style="color:var(--lime)">claude-wrapped</b></p></section>`);

const deck = document.getElementById('deck');
deck.innerHTML = cards.join('');
const els = [...deck.children], bar = document.getElementById('bar'), cnt = document.getElementById('count');
const prev = document.getElementById('prev'), next = document.getElementById('next');
bar.innerHTML = els.map(() => '<span></span>').join('');
const segs = [...bar.children];
let cur = -1;
const show = i => { if (i === cur) return; cur = i; els.forEach((c,k)=>c.classList.toggle('on',k===i)); segs.forEach((s,k)=>s.classList.toggle('done',k<=i)); cnt.textContent = `${i+1} / ${els.length}`; prev.disabled = i===0; next.disabled = i===els.length-1; };
const go = i => { i = Math.max(0, Math.min(els.length-1, i)); els[i].scrollIntoView({behavior:'smooth',block:'nearest',inline:'start'}); };
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting && e.intersectionRatio > .6) show(els.indexOf(e.target)); }), {root:deck, threshold:[.6]});
els.forEach(c => io.observe(c));
prev.addEventListener('click', () => go(cur-1));
next.addEventListener('click', () => go(cur+1));
deck.addEventListener('click', e => { const r = deck.getBoundingClientRect(); go(e.clientX - r.left > r.width*.33 ? cur+1 : cur-1); });
document.addEventListener('keydown', e => { if (e.key==='ArrowRight'||e.key===' ') { e.preventDefault(); go(cur+1); } if (e.key==='ArrowLeft') { e.preventDefault(); go(cur-1); } });
show(0);

// Story images: draws each card at 1080 x 1920 with the top 270 px, bottom 342 px
// and 72 px on each side kept clear for Instagram's own buttons.
const saveBtn = document.getElementById('save'), shots = document.getElementById('shots'), imgs = document.getElementById('imgs');
const loadLib = () => window.html2canvas ? Promise.resolve() : new Promise((ok, fail) => {
  const t = document.createElement('script');
  t.src = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js';
  t.onload = ok; t.onerror = () => fail(new Error('Could not load the image tool. Check your internet connection.'));
  document.head.appendChild(t);
});
saveBtn.addEventListener('click', async e => {
  e.stopPropagation();
  if (imgs.children.length) { shots.classList.add('open'); return; }
  saveBtn.textContent = 'Drawing…';
  try {
    await loadLib(); await document.fonts.ready;
    const stage = document.createElement('div');
    stage.style.cssText = 'position:fixed;left:0;top:0;width:360px;height:640px;z-index:-1';
    document.body.appendChild(stage);
    for (let i = 0; i < els.length; i++) {
      const k = els[i].cloneNode(true);
      k.classList.add('on', 'shot');
      stage.replaceChildren(k);
      const canvas = await html2canvas(k, {scale: 3, width: 360, height: 640, backgroundColor: null, logging: false});
      const img = document.createElement('img');
      img.src = canvas.toDataURL('image/png');
      img.alt = `Story image ${i + 1}`;
      imgs.appendChild(img);
      saveBtn.textContent = `Drawing ${i + 1} / ${els.length}`;
    }
    stage.remove();
    shots.classList.add('open');
  } catch (err) {
    alertBox(err.message);
  }
  saveBtn.textContent = 'Save story images';
});
const alertBox = msg => { imgs.innerHTML = ''; const p = document.createElement('p'); p.textContent = msg; imgs.appendChild(p); shots.classList.add('open'); };
document.getElementById('closeShots').addEventListener('click', () => shots.classList.remove('open'));
}
</script>
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path, help="data export .zip or conversations.json")
    ap.add_argument("--name", help="your first name for the title card")
    ap.add_argument("--year", type=int, help="only count chats started in this year")
    ap.add_argument("--config", type=Path, default=Path("wrapped_config.json"),
                    help="optional extra stats and highlight card (see README)")
    ap.add_argument("--out", type=Path, default=Path("my-claude-wrapped.html"))
    args = ap.parse_args()

    stats = build_stats(load_conversations(args.export), args.name, args.year)
    if args.config.exists():
        extra = json.loads(args.config.read_text(encoding="utf-8"))
        stats.update({k: v for k, v in extra.items() if v not in (None, "", [])})

    template = TEMPLATE
    start, end = template.index("/*STATS*/") + len("/*STATS*/"), template.index("/*END*/")
    data = json.dumps(stats, ensure_ascii=False).replace("</", "<\\/")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(template[:start] + data + template[end:], encoding="utf-8")

    print(f"{stats['chats']} chats, {stats['replies']} replies, record day {stats['busiest_day']['date']}.")
    print(f"Done: open {args.out} in your browser.")


if __name__ == "__main__":
    main()
