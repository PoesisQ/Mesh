"""Exercise actual Mesh message rendering and attachment preview, offline."""
import asyncio
import os
import tempfile
import sys
from pathlib import Path

from aiohttp import web
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright
from main import Server
from fabric import Node
from switchboard import asset

DEMO = """library ieee;
use ieee.std_logic_1164.all;

entity register_bit is
  port (clk, d : in std_logic;
        q : out std_logic);
end entity;

architecture rtl of register_bit is
begin
  process (clk)
  begin
    if rising_edge(clk) then
      q <= d;  -- 上升沿采样
    end if;
  end process;
end architecture;
"""


def originals():
    cid = os.getenv('MESH_TEST_READ_CID')
    if not cid:
        return []
    from webcli import request
    home = Path(os.environ['LOCALAPPDATA']) / 'FAM' / 'Mesh'

    def read(**kw):
        return request(home, dict(op='reading321',data=dict(cid=cid, **kw)))
    idx = read()
    rows = []
    for index in range(idx['total']):
        text = ''
        while True:
            data = read(i=index, pos=len(text), version=idx['version'])
            text += data['rows'][0]['text']
            if data['next'] > index:
                break
            assert data['pos'] == len(text)
        if data['rows'][0]['role'] != 'user':
            rows.append(text)
    return rows


async def exercise(browser, url, real, out):
    for tone, width in [('light', 390), ('dark', 1200)]:
        p = await browser.new_page(viewport={'width':width, 'height':850}, color_scheme=tone,
                                   is_mobile=width==390,has_touch=width==390,reduced_motion='reduce')
        errors=[]
        p.on('pageerror',lambda e:errors.append(e.message[:100]))
        await p.route('**/*',lambda r:r.continue_() if r.request.url.startswith('http://127.0.0.1:') else r.abort())
        await p.goto(url)
        await p.wait_for_function("()=>typeof state!=='undefined' && !!state?.me")
        info = await p.evaluate(r"""async ({tone,sample,real})=>{
          document.documentElement.dataset.tone=tone;
          const ensure=(ok,s)=>{if(!ok)throw Error(s)};
          const block=(s,lang='vhdl')=>readable('~~~'+lang+'\n'+s+'~~~').querySelector('pre code');
          const t=block(sample);
          ensure(t.textContent===sample,'copy');
          for(const x of ['keyword','type','operator','built_in','comment','variable']){
            ensure(t.querySelector('.hljs-'+x),x)
          }
          const snippet="IF clk'event and clk='1' THEN\n a <= X\"C3\"; n := 16#fa#; -- <b> & test\nEND IF;\n";
          for(const lang of ['VHDL','vhd','VHD','vhdl-2008']){
            const c=block(snippet,lang);
            ensure(c.textContent===snippet&&c.querySelector('.hljs-string')&&c.querySelector('.hljs-number')&&c.querySelector('.hljs-symbol')&&!c.querySelector('b'),lang)
          }
          ensure(block(sample,'').classList.contains('syntax3151'),'detect');
          ensure(!block(sample,'text').querySelector('span'),'explicit plain text');
          ensure(!block('TEST <b>hello</b>\n','unsupported').querySelector('span,b'),'unknown');
          ensure(block('always @(posedge clk) q <= d;\n','verilog').querySelector('.hljs-keyword'),'verilog');
          ensure(block('add A, 31\n','asm').querySelector('.hljs-keyword'),'asm');
          ensure(block('if let Some(x) = t { f(x); }\n','rust').querySelector('.hljs-keyword'),'old language');
          let tagged=0,styled=0,plain=0;
          for(const text of real){
            const expected=md39.parse(text,{}).filter(b=>b.type==='fence'&&b.info.trim().toLowerCase()==='vhdl');
            const el=readable(text);
            const actual=[...el.querySelectorAll('pre code.language-vhdl')];
            ensure(expected.length===actual.length,'count');
            for(const [i,c] of actual.entries()){
              ensure(c.textContent===expected[i].content,'original changed');
              tagged++;
              if(c.classList.contains('syntax3151')&&c.querySelector('span'))styled++;
              else plain++
            }
          }
          ensure(!real.length||tagged>0,'test had no VHDL');
          for(const ext of ['vhd','VHDL','v','sv','vh','svh','asm']){
            const host=document.body.appendChild(document.createElement('div'));
            await preview311(host,new Blob([sample]),'test.'+ext);
            ensure(host.querySelector('.syntax3151')?.textContent===sample,ext);
            host.remove()
          }
          panel('数字系统设计 · 代码',host=>host.append(readable('~~~vhdl\n'+sample+'~~~')));
          const live=document.querySelector('#inside pre code');
          const colors=new Set([...live.querySelectorAll('span')].map(x=>getComputedStyle(x).color));
          ensure(colors.size>=4,'CSS '+colors.size);
          ensure(live.textContent===sample,'final');
          return {tagged,styled,plain,colors:colors.size}
        }""",dict(tone=tone,sample=DEMO,real=real))
        print(tone,info,flush=True)
        assert info['styled'] == info['tagged'] and not info['plain']
        if out:
            await p.wait_for_timeout(450)
            await p.screenshot(path=out/('vhdl-'+tone+'.png'))
        assert not errors,errors
        await p.close()


async def main():
    real=originals()
    with tempfile.TemporaryDirectory() as tmp:
        n=Node(Path(tmp).resolve(),lab=True)
        host=Server(n)
        app=web.Application()
        app.router.add_post('/api',host.api)
        app.router.add_get('/{name:.*}',asset)
        try:
            async with TestServer(app,host='127.0.0.1') as site:
                host.origin=str(site.make_url('/')).rstrip('/')
                async with async_playwright() as pw:
                    browser=await pw.chromium.launch(channel='msedge',headless=True)
                    try:
                        await exercise(browser,host.origin+'/#desk-'+host.secret,real,
                                       Path(sys.argv[1]) if len(sys.argv)>1 else None)
                    finally:
                        await browser.close()
        finally:
            await n.shutdown()
            await n.shared.close()
            await n.dsh312.close()


if __name__=='__main__':
    asyncio.run(main())
