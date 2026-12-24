"""Test actual packaged dashboard routes in Chromium. Never run a game or claim native UI coverage."""
import os,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
from playwright.sync_api import sync_playwright
from home_viewport import check_layout

sample=[
    dict(id="CUSA15000",title="Gundam Maxiboost ON",platform="PS4",linked=True,installed=True),
    dict(id="GAME-1a20934c-7610-438b-91fa-4eaf772ad732",title="Long title "*18,platform="PS5",installed=True),
    dict(id="CUSA00012",title="Another game",platform="PS4",installed=False)
]
def run(apk, pictures):
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        root=Path(tmp)
        with ZipFile(apk) as z:
            for name in ["index.html","home.css","home.js","logo.png","guide.js"]:
                (root/name).write_bytes(z.read("assets/ppss44/"+name))
        pictures.mkdir(parents=True,exist_ok=True)
        chrome=pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        sizes=[(568,320),(640,360),(720,405),(800,360),(900,416),(923,427),(1024,768),(1280,720),(1536,709)]
        for w,h in sizes:
            p=chrome.new_page(viewport={"width":w,"height":h},reduced_motion="reduce")
            errors=[]
            p.on("pageerror",lambda e:errors.append(str(e)))
            p.add_init_script("""window.calls=[];window.Deck={send:(...args)=>calls.push(args),handleBack:()=>{}}""")
            p.goto((root/'index.html').as_uri())
            p.evaluate("document.fonts.ready")
            def press(a):
                container=p.locator("#overlay") if p.locator("#overlay").is_visible() else p
                container.locator('[data-action="'+a+'"]:visible').first.click(timeout=2000)
            def key(k): p.evaluate('k=>receive("key",k)',k)
            def sync(g): p.evaluate('g=>receive("synced",JSON.stringify(g))',g)
            def sent(route,id=""):
                assert p.evaluate("calls.at(-1)")==[route,id],(w,route,p.evaluate("calls.at(-1)"))
            def snap(name):
                if w==1536:
                    p.evaluate("document.body.classList.remove('pad')")
                    p.screenshot(path=str(pictures/(name+".jpg")),quality=89)
            def check():
                failures=p.evaluate("""()=>{
                    const r=s=>document.querySelector(s).getBoundingClientRect();
                    let bad=[];
                    for (const [a,b] of [['.word','nav'],['nav','.clock'],['footer .row','footer>button']])
                        if (r(a).right>r(b).left+1) bad.push([a,b]);
                    for(const el of document.querySelectorAll('button:not(.tile):not(.game),.sheet,.right,.pane,.detail')){
                        if(el.scrollWidth>el.clientWidth+2)bad.push([el.dataset.action||el.className,el.clientWidth,el.scrollWidth]);
                    }
                    if(document.querySelector('.sheet')){
                         const s=r('.sheet');
                         if(s.top<0 || s.bottom>innerHeight+1)bad.push(['sheet bounds']);
                    }
                    return bad;
                }""")
                assert not failures,(w,h,failures)
            check_layout(p,h)
            check()
            snap('first-launch')
            key("Enter")
            check()
            press("add");sent("add")
            sync(sample[:1]);check_layout(p,h);check();snap("home")
            key("Options");check();snap("game")
            key("Escape")
            sync(sample)
            for game in sample:
                for cmd in ["play","details","compat","gamesettings","saves","patches","trophies"]:
                    key("Options");check()
                    p.locator('.sheet [data-action="'+cmd+"-"+game["id"]+'"]').click(timeout=2500)
                    sent("details" if cmd=="play" and not game["installed"] else "gameCompat" if cmd=="compat" else cmd,game["id"])
                key("ArrowRight")
            key("PageDown");check();press("library");sent("library")
            key("PageDown");check();snap("settings")
            for section,items in {"play":["native","drivers","compatibility"],"games":["library","downloads","allPatches","allTrophies"],"profile":["notifications","profile","friends"]}.items():
                press("group-"+section);check()
                for item in items:
                    press(item);sent("settings" if item=="native" else item)
            press("group-help");check()
            press("guide");check();press("controls");check();key("Escape")
            press("reference");check()
            assert p.locator("article small").count()==114
            assert p.locator("#results").bounding_box()["height"]>=h*.25
            total=0
            for topic in range(1,7):
                press("topic-"+str(topic))
                count=p.locator("article small").count()
                assert count>0
                total+=count
            assert total==114
            press("topic-0")
            p.locator("#lookup").fill("gpu.present_mode")
            assert p.locator("article small").count()==1
            p.locator("#lookup").fill("")
            check();snap("guide")
            key("Escape");key("Escape");check_layout(p,h)
            key("Escape");check();key("Escape")
            assert not errors,errors
            p.close()
            print("PASS dashboard", w,h)
        chrome.close()

if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
