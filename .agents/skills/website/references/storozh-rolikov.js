/*vpz сторож беззвучных роликов-петель (15.10.2026). Вставить в страницу перед </body> как <script>…</script>.
  Зачем: ролик-петля, запущенный при входе в экран, без сторожа играет дальше за экраном; на длинной странице телефон
  декодирует десяток роликов разом и лагает при скролле. Обложка, поставленная в последний момент, даёт пустую коробку.
  Что делает, только для беззвучных роликов без кнопок плеера (muted, без controls):
  1) за 1500px до экрана по расстоянию на странице (а не по «видимости»: ролик в закрытом раскрывающемся блоке тоже
     получает обложку заранее) ставит обложку из data-poster и переводит preload="none" в "auto";
  2) ушёл за экран (запас 300px) и играл -> пауза; вернулся -> играет дальше с того же места;
  3) чужой play() вне экрана или на скрытой вкладке гасится и откладывается до появления;
  4) вкладка скрыта -> пауза, вернулась -> продолжает.
  Ролики со звуком и с controls не трогает. data-src не трогает: его забирает загрузчик страницы.
  Повторная вставка безопасна: второй экземпляр гасит флаг window.__vpzd.
  Проверка: pre-show-check.mjs, проход roliki. Правила записи (код может жить в строке конфига сервера): без одинарных
  кавычек, без знака доллара, без закрывающего тега скрипта.*/
(function(){if(window.__vpzd)return;window.__vpzd=1;if(!("IntersectionObserver" in window)||!window.WeakMap)return;
var seen=new WeakMap(),vis=new WeakMap();
function ml(v){return (v.muted||v.defaultMuted||v.hasAttribute("muted"))&&!v.controls}
function go(v){var p=v.play();if(p&&p.catch)p.catch(function(){})}
function warm(v){var p=v.getAttribute("data-poster");if(p&&!v.getAttribute("poster"))v.poster=p;if(ml(v)&&v.getAttribute("src")&&v.preload=="none")v.preload="auto"}
var io=new IntersectionObserver(function(es){es.forEach(function(e){var v=e.target;vis.set(v,e.isIntersecting);if(!ml(v))return;if(e.isIntersecting){if(v.__vpzw&&!document.hidden){v.__vpzw=0;go(v)}}else if(!v.paused){v.__vpzw=1;v.pause()}})},{rootMargin:"300px 0px"});
var cold=[],raf=0;function chk(){raf=0;var h=innerHeight;for(var i=cold.length-1;i>=0;i--){var r=cold[i].getBoundingClientRect();if(r.bottom>-1500&&r.top<h+1500){warm(cold[i]);cold.splice(i,1)}}}
function q(){if(!raf)raf=requestAnimationFrame(chk)}addEventListener("scroll",q,{passive:true});addEventListener("resize",q);
function add(v){if(seen.has(v))return;seen.set(v,1);io.observe(v);cold.push(v);q();v.addEventListener("play",function(){if(ml(v)&&(vis.get(v)===false||document.hidden)){v.__vpzw=1;v.pause()}})}
function scan(){var a=document.getElementsByTagName("video");for(var i=0;i<a.length;i++)add(a[i])}
if(document.readyState=="loading")document.addEventListener("DOMContentLoaded",scan);else scan();
if(window.MutationObserver)new MutationObserver(function(ms){for(var i=0;i<ms.length;i++){var ns=ms[i].addedNodes;for(var j=0;j<ns.length;j++){var n=ns[j];if(n.nodeType!=1)continue;if(n.tagName=="VIDEO")add(n);else if(n.getElementsByTagName){var a=n.getElementsByTagName("video");for(var k=0;k<a.length;k++)add(a[k])}}}}).observe(document.documentElement,{childList:true,subtree:true});
document.addEventListener("visibilitychange",function(){var a=document.getElementsByTagName("video");for(var i=0;i<a.length;i++){var v=a[i];if(!ml(v))continue;if(document.hidden){if(!v.paused){v.__vpzh=1;v.pause()}}else if(v.__vpzh){v.__vpzh=0;if(vis.get(v)!==false)go(v);else v.__vpzw=1}}});
})();
