#!/usr/bin/env python3
"""vau-web-build.py: язык движения владельца (законы вау-слоя роликов) как GSAP-модуль для сайта.

Сайт двигается теми же кривыми и числами, что и рилсы: вход arrive/rise/pop/grow, каскад, уход, барабан цифр,
перелив секций, покой, дрейф, нажатие. Числа берутся из приватного motion-lib (условно: нет папки = нейтральный
набор, раздаваемый скилл чистый), переносы приёмов подключаются файлами perenosy/*.js со статусом «принят».

Гейт уместности живёт не здесь, а в фазе 07: атрибут data-vau ставится только на элементы выбранной идеи
(data-ideya). Скилл find-animation-opportunities работает фильтром: какие из этих элементов двигать и где движение
запрещено. Отклик контрола на нажатие (data-vau-press) = состояние контрола, а не эффект. Модуль ничего не анимирует без атрибута.
Закон 3 v3.0 (SKILL.md): движение исполняет выбранную идею, экран без data-vau не брак, числа эффектов на
экран нормой не бывает.

    vau-web-build.py --out <папка сайта>            -> <папка>/vau-web.js (+ vau-web.manifest.json)
    vau-web-build.py --selftest                     -> сверка кривых с Python-законами (допуск 0.001), node --check,
                                                       прогон в headless Chromium (playwright), код 0 = зелёный
    VAU_MOTION_LIB=/nonexistent vau-web-build.py    -> нейтральный набор (стенд без приватного слоя)
    --orbita -> подключить orbita-huka.js (по умолчанию выключена: решение)
"""

# Windows: весь текст в UTF-8, иначе русские буквы ломают чтение файлов и вывод
import os as _os, sys as _sys
if __name__ == "__main__" and _os.name == "nt" and not _sys.flags.utf8_mode:
    import subprocess as _sp
    _argv = getattr(_sys, "orig_argv", [_sys.executable] + _sys.argv)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _argv[1:], env=dict(_os.environ, PYTHONUTF8="1")))

import argparse, json, os, subprocess, sys, tempfile, textwrap
from pathlib import Path

DEFAULT_LIB = Path.home() / ".business/config/montage/motion-lib"

# нейтральный набор: тот же словарь полей, что у tokeny.json владельца, числа усреднённые (не его)
NEUTRAL = {
    "arrive": {"dur": 0.6, "sila_melkoe": 1.5, "sila_krupnoe": 0.9, "sila_huk": 1.0, "put_px": 60},
    "pop": {"dur": 0.6, "sila": 1.5, "put_px": 60, "elast": 1.0},
    "rise": {"dur": 0.6, "dist": 36, "blur": 8, "sila": 1.5},
    "grow": {"dur": 0.6},
    "leave": {"dur": 0.6, "stepen": 2.4, "put_px": 120},
    "cascade": {"predmet_umolch": 0.14, "slovo_umolch": 0.05},
    "idle": {"vkl": True, "hod_x": 2.0, "hod_y": 4.0, "povorot": 0.4, "period": 5.0},
    "drift": {"vkl": True, "px_s": 30, "hod_max": 100},
    "press": {"dur": 0.22, "glubina": 0.05},
    "bezier": {"smooth": [0.22, 0.61, 0.18, 1], "spring": [0.32, 0.72, 0, 1]},
    "hod": {"baraban_s": 1.0},
    "pereliv": {"uhod": 0.5, "pereliv": 0.6, "naklon": 104},
}


def lib_path():
    p = os.environ.get("VAU_MOTION_LIB")
    return Path(p) if p else DEFAULT_LIB


def load_tokens():
    lib = lib_path()
    f = lib / "tokeny.json"
    if f.is_file():
        tok = json.load(open(f))
        return tok, "vladelec", lib
    return NEUTRAL, "neutral", None


def load_perenosy(lib, orbita):
    """Принятые переносы приёмов: строки JS (без имён пакетов автора, страж §46 это уже судил)."""
    js, used = [], []
    if not lib:
        return "", used
    reg = lib / "perenosy.json"
    accepted = set()
    if reg.is_file():
        for p in json.load(open(reg)).get("perenosy", []):
            st = str(p.get("status", p.get("prinyat", "принят"))).lower()
            if "прин" in st or st in ("accepted", "true"):
                accepted.add(p["id"])
    for name in ("baraban-cifr", "pereliv-holsta") + (("orbita-huka",) if orbita else ()):
        f = lib / "perenosy" / (name + ".js")
        if f.is_file() and (not accepted or name in accepted):
            js.append(open(f).read())
            used.append(name)
    return "\n".join(js), used


def num(x):
    s = ("%.6f" % float(x)).rstrip("0").rstrip(".")
    return s if s else "0"


def build_js(tok, perenosy_js, istochnik):
    g = lambda *k, **d: _get(tok, k, d.get("d"))
    k_leave = num(g("leave", "stepen", d=2.6))
    sila_rise = num(g("rise", "sila", d=g("arrive", "sila_melkoe", d=1.7)))
    sila_pop = num(g("pop", "sila", d=1.7))
    elast = num(g("pop", "elast", d=1.0))
    bz = "\n".join('  gsap.registerEase("vauBz_%s",vauBezier(%s));' % (n, ",".join(num(a) for a in v))
                   for n, v in sorted((tok.get("bezier") or {}).items()))
    cfg = {
        "arrive": {"dur": g("arrive", "dur", d=0.62), "put": g("arrive", "put_px", d=70),
                   "sila": {"melkoe": g("arrive", "sila_melkoe", d=1.7), "krupnoe": g("arrive", "sila_krupnoe", d=0.9)}},
        "pop": {"dur": g("pop", "dur", d=0.62)},
        "rise": {"dur": g("rise", "dur", d=0.62), "dist": g("rise", "dist", d=42), "blur": g("rise", "blur", d=10)},
        "grow": {"dur": g("grow", "dur", d=0.62)},
        "leave": {"dur": g("leave", "dur", d=0.62), "put": g("leave", "put_px", d=140)},
        "cascade": {"predmet": g("cascade", "predmet_umolch", d=0.16), "slovo": g("cascade", "slovo_umolch", d=0.06)},
        "idle": g("idle", d={"vkl": True, "hod_x": 3, "hod_y": 5, "povorot": 0.5, "period": 5.2}),
        "drift": g("drift", d={"vkl": True, "px_s": 40, "hod_max": 120}),
        "press": g("press", d={"dur": 0.25, "glubina": 0.06}),
        "baraban_s": g("hod", "baraban_s", d=1.0),
        "pereliv": {"dur": g("pereliv", "pereliv", d=0.62), "naklon": g("pereliv", "naklon", d=104)},
        "istochnik": istochnik,
    }
    return textwrap.dedent("""\
    /* vau-web.js: язык движения владельца для сайта. Сгенерирован vau-web-build.py (website), источник чисел: %(ist)s.
       Ничего не двигает без data-vau: атрибут ставит фаза 07 только на элементы выбранной идеи (data-ideya), а find-animation-opportunities
       служит фильтром (какие из них двигать, где движение запрещено); экран без data-vau не брак.
       Требует window.gsap; ScrollTrigger не обязателен (есть IntersectionObserver-путь). */
    (function(){
      if(typeof window==="undefined"||!window.gsap){return;}
      var gsap=window.gsap, CFG=%(cfg)s;
      var RM=window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      var DESKTOP=!(window.matchMedia&&window.matchMedia("(max-width: 1023px)").matches);
      function vauBezier(x1,y1,x2,y2){return function(u){var lo=0,hi=1,m,x;for(var i=0;i<40;i++){m=(lo+hi)/2;x=3*(1-m)*(1-m)*m*x1+3*(1-m)*m*m*x2+m*m*m;if(x<u)lo=m;else hi=m;}m=(lo+hi)/2;return 3*(1-m)*(1-m)*m*y1+3*(1-m)*m*m*y2+m*m*m;};}
      function vauBack(s,u){var q=Math.min(Math.max(u,0),1)-1;return q===-1?0:1+(s+1)*q*q*q+s*q*q;}
      function vauPopSt(d){return Math.max(0.2,1+(d-Math.min(1,d))*0.55*%(elast)s);}
      gsap.registerEase("vauGrow",function(u){return u*u*u*(u*(6*u-15)+10);});
      gsap.registerEase("vauLeave",function(u){return Math.pow(u,%(k)s);});
      gsap.registerEase("vauExpoIn",function(u){return u<=0?0:Math.pow(2,10*(u-1));});
      gsap.registerEase("vauEmilOut",vauBezier(0.23,1,0.32,1));
      gsap.registerEase("vauMiddle",function(u){return u<0.5?Math.pow(2*u,3)/2:1-Math.pow(2*(1-u),3)/2;});
      gsap.registerEase("vauRiseP",function(u){return Math.min(1,vauBack(%(sr)s,u));});
      gsap.registerEase("vauRiseO",function(u){return Math.min(1,Math.max(0,1.6*vauBack(%(sr)s,u)));});
      gsap.registerEase("vauPopO",function(u){return Math.min(1,Math.max(0,1.6*vauBack(%(sp)s,u)));});
      gsap.registerEase("vauPopX",function(u){var d=vauBack(%(sp)s,u);return Math.max(0.001,d)/Math.sqrt(vauPopSt(d));});
      gsap.registerEase("vauPopY",function(u){var d=vauBack(%(sp)s,u);return Math.max(0.001,d)*vauPopSt(d);});
    %(bz)s
      window.vauEase={grow:"vauGrow",leave:"vauLeave",back:function(s){return "back.out("+s+")";}};
      window.vauKrivye={grow:function(u){return u*u*u*(u*(6*u-15)+10);},leave:function(u){return Math.pow(u,%(k)s);},back:vauBack};

      /* ---- переносы приёмов (принятые), своя реализация ---- */
    %(perenosy)s

      function finalState(el){el.style.opacity="";el.style.transform="";el.style.filter="";}
      function children(el){var c=el.querySelectorAll("[data-vau-cascade]");return c.length?Array.prototype.slice.call(c):[el];}
      function shag(el){var v=el.getAttribute("data-vau-cascade");return v==="slovo"?CFG.cascade.slovo:CFG.cascade.predmet;}

      /* ---- вход: arrive | rise | pop | grow ---- */
      function vhod(el){
        var z=el.getAttribute("data-vau"), items=children(el), tl=gsap.timeline();
        if(RM){items.forEach(finalState);return tl;}
        var t=0;
        items.forEach(function(it){
          var d=parseFloat(it.getAttribute("data-vau-delay")||"0")||0, at=t+d;
          if(z==="arrive"){var kr=it.getAttribute("data-vau-size")==="krupnoe";
            tl.fromTo(it,{y:CFG.arrive.put,opacity:0},{y:0,opacity:1,duration:CFG.arrive.dur,ease:"back.out("+(kr?CFG.arrive.sila.krupnoe:CFG.arrive.sila.melkoe)+")"},at);}
          else if(z==="rise"){
            tl.fromTo(it,{y:CFG.rise.dist,opacity:0},{y:0,duration:CFG.rise.dur,ease:"vauRiseP"},at);
            tl.fromTo(it,{opacity:0},{opacity:1,duration:CFG.rise.dur,ease:"vauRiseO"},at);
            if(DESKTOP&&CFG.rise.blur>0){tl.fromTo(it,{filter:"blur("+CFG.rise.blur+"px)"},{filter:"blur(0px)",duration:CFG.rise.dur,ease:"vauRiseP",clearProps:"filter"},at);}}
          else if(z==="pop"){
            tl.fromTo(it,{scaleX:0.001,scaleY:0.001,opacity:0},{scaleX:1,scaleY:1,opacity:1,duration:CFG.pop.dur,ease:"none",
              onUpdate:function(){var u=this.progress();gsap.set(it,{scaleX:gsap.parseEase("vauPopX")(u),scaleY:gsap.parseEase("vauPopY")(u),opacity:gsap.parseEase("vauPopO")(u)});},
              onComplete:function(){gsap.set(it,{scaleX:1,scaleY:1,opacity:1});}},at);}
          else {tl.fromTo(it,{opacity:0,y:12},{opacity:1,y:0,duration:CFG.grow.dur,ease:"vauGrow"},at);}
          t+=shag(el);
        });
        return tl;
      }
      /* ---- уход (по вызову: window.vauLeave(el)) ---- */
      window.vauLeave=function(el){if(RM){el.style.opacity="0";return;}return gsap.to(el,{y:CFG.leave.put,opacity:0,duration:CFG.leave.dur,ease:"vauLeave"});};

      /* ---- барабан цифр: data-vau="baraban" data-vau-to="1990" ---- */
      function baraban(el){
        var to=parseFloat((el.getAttribute("data-vau-to")||el.textContent).replace(/[^0-9.\\-]/g,""))||0, dec=(String(el.getAttribute("data-vau-to")||"").split(".")[1]||"").length;
        var pre=el.getAttribute("data-vau-prefix")||"", suf=el.getAttribute("data-vau-suffix")||"";
        var fmt=function(v){var s=v.toFixed(dec);return pre+s.replace(/\\B(?=(\\d{3})+(?!\\d))/g,"\\u2009")+suf;};
        if(RM){el.textContent=fmt(to);return;}
        var o={u:0};
        return gsap.to(o,{u:1,duration:CFG.baraban_s,ease:"none",onUpdate:function(){
          var q=window.vauBarabanCifra?window.vauBarabanCifra(o.u,1e6)/1e6:o.u*o.u*o.u*(o.u*(6*o.u-15)+10);
          el.textContent=fmt(to*q);},onComplete:function(){el.textContent=fmt(to);}});
      }
      /* ---- перелив секции: data-vau="pereliv" (маска волны, если перенос подключён; иначе grow) ---- */
      function pereliv(el){
        if(RM||!window.vauPerelivMaska){return vhod(el);}
        var o={d:0};
        return gsap.to(o,{d:1,duration:CFG.pereliv.dur,ease:"vauGrow",onUpdate:function(){var m=window.vauPerelivMaska(o.d,CFG.pereliv.naklon);
          el.style.webkitMaskImage=el.style.maskImage=(m===null?"linear-gradient(#000 0 0)":m);if(m==="none"){el.style.webkitMaskImage=el.style.maskImage="";}},
          onComplete:function(){el.style.webkitMaskImage=el.style.maskImage="";}});
      }
      /* ---- жизнь: покой и дрейф (никогда не на тексте абзацев) ---- */
      function idle(el){if(RM||!CFG.idle.vkl)return;var p=CFG.idle.period;
        gsap.to(el,{x:"+="+CFG.idle.hod_x,y:"-="+CFG.idle.hod_y,rotation:CFG.idle.povorot,duration:p/2,ease:"sine.inOut",yoyo:true,repeat:-1});}
      function drift(el){if(RM||!CFG.drift.vkl)return;var h=Math.min(CFG.drift.hod_max,parseFloat(el.getAttribute("data-vau-drift")||CFG.drift.hod_max));
        gsap.to(el,{y:"-="+h,duration:h/CFG.drift.px_s,ease:"none",yoyo:true,repeat:-1});}
      /* ---- нажатие: data-vau-press ---- */
      function press(el){if(RM)return;var s=1-CFG.press.glubina;
        el.addEventListener("pointerdown",function(){gsap.to(el,{scale:s,duration:CFG.press.dur,ease:"vauGrow"});});
        var up=function(){gsap.to(el,{scale:1,duration:CFG.press.dur,ease:"back.out(1.7)"});};
        el.addEventListener("pointerup",up);el.addEventListener("pointerleave",up);el.addEventListener("pointercancel",up);}

      var RUN={arrive:vhod,rise:vhod,pop:vhod,grow:vhod,baraban:baraban,pereliv:pereliv};
      function prepare(el){var z=el.getAttribute("data-vau");if(RM)return;
        if(z==="baraban")return; if(z==="pereliv"&&window.vauPerelivMaska)return;
        children(el).forEach(function(it){it.style.opacity="0";});}
      function fire(el){if(el.__vau)return;el.__vau=true;var z=el.getAttribute("data-vau");(RUN[z]||vhod)(el);}
      function watch(el){
        if(window.ScrollTrigger){window.ScrollTrigger.create({trigger:el,start:"top 85%%",once:true,onEnter:function(){fire(el);}});return;}
        if(!("IntersectionObserver" in window)){fire(el);return;}
        var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){io.unobserve(el);fire(el);}});},{rootMargin:"0px 0px -15%% 0px"});
        io.observe(el);
      }
      function init(root){root=root||document;
        var els=Array.prototype.slice.call(root.querySelectorAll("[data-vau]"));
        els.forEach(prepare);if(RM){els.forEach(fire);}else{els.forEach(watch);}
        Array.prototype.forEach.call(root.querySelectorAll("[data-vau-idle]"),idle);
        Array.prototype.forEach.call(root.querySelectorAll("[data-vau-drift]"),drift);
        Array.prototype.forEach.call(root.querySelectorAll("[data-vau-press]"),press);
        return els.length;}
      window.vauWeb={init:init,fire:fire,cfg:CFG,reduced:RM};
      if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",function(){init();});}else{init();}
    })();
    """) % {"ist": istochnik, "cfg": json.dumps(cfg, ensure_ascii=False), "k": k_leave, "sr": sila_rise, "sp": sila_pop,
            "elast": elast, "bz": bz, "perenosy": textwrap.indent(perenosy_js, "  ") if perenosy_js else "  /* переносы не подключены: нейтральный набор */"}


def _get(d, keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def build(out_dir, orbita=False):
    tok, ist, lib = load_tokens()
    perenosy_js, used = load_perenosy(lib, orbita)
    js = build_js(tok, perenosy_js, ist)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "vau-web.js").write_text(js)
    man = {"istochnik": ist, "motion_lib": str(lib) if lib else None, "perenosy": used, "orbita": orbita,
           "kontrakt": {"data-vau": ["arrive", "rise", "pop", "grow", "baraban", "pereliv"],
                        "data-vau-cascade": ["predmet", "slovo"], "data-vau-size": ["melkoe", "krupnoe"],
                        "data-vau-to/prefix/suffix": "барабан", "data-vau-idle": "покой", "data-vau-drift": "дрейф px", "data-vau-press": "нажатие"},
           "gate": "атрибуты ставятся только на элементы выбранной идеи (data-ideya); find-animation-opportunities = фильтр фазы 07 (какие из них двигать, где движение запрещено); data-vau-press = состояние контрола, не эффект; текст абзацев, каждую карточку подряд и орбиты не помечать; экран без data-vau не брак (закон 3)"}
    (out / "vau-web.manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return out / "vau-web.js", man


# ------------------------------------------------------------------ стенд
def _py_curves():
    return {"grow": lambda u: u * u * u * (u * (6 * u - 15) + 10), "leave": lambda u, k: u ** k,
            "back": lambda s, u: (0.0 if u == 0 else 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2)}


def selftest():
    ok = True
    def rep(name, cond, info=""):
        nonlocal ok
        ok = ok and cond
        print(("  OK    " if cond else "  FAIL  ") + name + (("  " + info) if info else ""))
    tmp = Path(tempfile.mkdtemp(prefix="vau-web-"))
    js, man = build(tmp)
    rep("сборка: vau-web.js записан", js.is_file(), str(js))
    rep("сборка: источник чисел", man["istochnik"] in ("vladelec", "neutral"), man["istochnik"])
    r = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True)
    rep("node --check: синтаксис", r.returncode == 0, r.stderr.strip()[:200])
    # нейтральный набор без приватного слоя
    env = dict(os.environ, VAU_MOTION_LIB="/nonexistent")
    r = subprocess.run([sys.executable, __file__, "--out", str(tmp / "neutral")], env=env, capture_output=True, text=True)
    n = (tmp / "neutral/vau-web.js").read_text() if r.returncode == 0 else ""
    rep("нейтральный набор без motion-lib", r.returncode == 0 and "neutral" in n and "vauPerelivMaska=" not in n)
    # сверка кривых: Python-законы против JS (node) в t = 0.25 / 0.5 / 0.75, допуск 0.001
    tok, _, _ = load_tokens()
    k = float(_get(tok, ("leave", "stepen"), 2.6)); s = float(_get(tok, ("pop", "sila"), 1.7))
    probe = ("global.window={gsap:{registerEase:function(){},parseEase:function(){}},matchMedia:function(){return{matches:false}}};"
             "global.document={readyState:'complete',querySelectorAll:function(){return[]},addEventListener:function(){}};"
             "require(%r);var K=window.vauKrivye;var out={};[0.25,0.5,0.75].forEach(function(u){out[u]=[K.grow(u),K.leave(u),K.back(%s,u)]});"
             "console.log(JSON.stringify(out));" % (str(js), s))
    r = subprocess.run(["node", "-e", probe], capture_output=True, text=True)
    try:
        got = json.loads(r.stdout.strip().splitlines()[-1]); py = _py_curves(); worst = 0.0
        for u in (0.25, 0.5, 0.75):
            exp = [py["grow"](u), py["leave"](u, k), py["back"](s, u)]
            worst = max(worst, *[abs(a - b) for a, b in zip(exp, got[str(u)])])
        rep("сверка кривых grow/leave/back с законами (допуск 0.001)", worst <= 0.001, "расхождение макс %.6f" % worst)
    except Exception as e:
        rep("сверка кривых", False, (r.stderr or str(e))[:200])
    # прогон в браузере: playwright + gsap из node_modules скретча (нет сети = SKIP, не падаем)
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  SKIP  браузер: playwright не установлен"); return ok
    gsap = None
    for c in (Path.home() / "node_modules/gsap/dist/gsap.min.js", Path("/opt/homebrew/lib/node_modules/gsap/dist/gsap.min.js")):
        if c.is_file(): gsap = c; break
    if gsap is None:
        r = subprocess.run(["npm.cmd" if os.name == "nt" else "npm", "i", "--silent", "--no-save", "gsap"], cwd=tmp, capture_output=True, text=True)
        c = tmp / "node_modules/gsap/dist/gsap.min.js"; gsap = c if c.is_file() else None
    if gsap is None:
        print("  SKIP  браузер: gsap недоступен (npm/сеть)"); return ok
    html = ("<html><body style='margin:0'><div style='height:2000px'></div>"
            "<h1 id=h data-vau='rise'><span data-vau-cascade='slovo'>Раз</span> <span data-vau-cascade='slovo'>Два</span></h1>"
            "<b id=n data-vau='baraban' data-vau-to='1990' data-vau-suffix=' ₽'>0</b>"
            "<button id=b data-vau-press>ok</button><div style='height:600px'></div>"
            "<script src='file://%s'></script><script src='file://%s'></script></body></html>" % (gsap, js))
    (tmp / "t.html").write_text(html)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto("file://" + str(tmp / "t.html"))
        pre = pg.eval_on_selector("#h span", "e=>getComputedStyle(e).opacity")
        rep("браузер: до прокрутки элемент data-vau скрыт", pre == "0", "opacity=" + pre)
        pg.evaluate("window.scrollTo(0,1800)"); pg.wait_for_timeout(1800)
        post = pg.eval_on_selector("#h span:last-child", "e=>getComputedStyle(e).opacity")
        rep("браузер: после прокрутки каскад слов дошёл до 1", abs(float(post) - 1) < 0.02, "opacity=" + post)
        txt = pg.inner_text("#n")
        rep("браузер: барабан дошёл до значения", txt.replace(" ", " ").strip() in ("1 990 ₽", "1990 ₽"), txt)
        pg2 = b.new_page(reduced_motion="reduce"); pg2.goto("file://" + str(tmp / "t.html")); pg2.wait_for_timeout(200)
        redm = pg2.eval_on_selector("#h span", "e=>getComputedStyle(e).opacity"); redn = pg2.inner_text("#n")
        rep("браузер: prefers-reduced-motion = финальные состояния без анимации", redm == "1" and "1" in redn, "opacity=%s текст=%s" % (redm, redn))
        b.close()
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="папка сайта, куда положить vau-web.js")
    ap.add_argument("--orbita", action="store_true", help="подключить орбиту хука (по умолчанию выключена)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        good = selftest()
        print("\n✅ vau-web: стенд зелёный" if good else "\n🛑 vau-web: стенд красный")
        sys.exit(0 if good else 1)
    if not a.out:
        ap.error("--out <папка сайта> или --selftest")
    js, man = build(a.out, a.orbita)
    print("vau-web.js -> %s\nисточник чисел: %s, переносы: %s" % (js, man["istochnik"], ", ".join(man["perenosy"]) or "нет"))
