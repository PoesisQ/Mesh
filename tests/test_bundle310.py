import io,json,tempfile,unittest,zipfile,os
from pathlib import Path
from wire import sha,un64
from desk import Problem
from bundle310 import Graph,relative,serve
import delivery310 as delivery,webjobs,evidence399
from PIL import Image

class TestPages(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name).resolve()
        for n in ['assets','img','more','not-linked','img/private']:(self.root/n).mkdir()
        self.entry=self.root/'index.html'
        self.entry.write_text('''<link rel="stylesheet" href="assets/main.css">
        <script src="assets/f.js"></script><a href="more/r.html#1">r</a>
        <a href="assets/secret.key">key</a>
        <img srcset="img/1.png 1x, img/2.png 2x"><img src="../x.png">
        <img src="https://remote.invalid/missing.png"><img src="unknown.png">
        <script>el.src='img/'+n+'.png'</script>''','utf8')
        (self.root/'assets/main.css').write_text('@import "next.css"; a{background:url("../img/3.png?v=2")}')
        (self.root/'assets/next.css').write_text('a{background:url("../img/4.png")}')
        (self.root/'assets/f.js').write_text("fetch('data.json')")
        (self.root/'data.json').write_text('{}')
        (self.root/'assets/data.json').write_text('unrelated')
        (self.root/'assets/secret.key').write_text('bad')
        (self.root/'more/r.html').write_text('<a href="../index.html">return</a><img src="../img/3.png">')
        for n in range(1,6):Image.new('RGB',(512,128),'blue').save(self.root/f'img/{n}.png')
        Image.new('RGB',(99,99),'red').save(self.root/'not-linked/5.png')
    def test_graph(self):
        g=Graph(self.entry,1<<27)
        self.assertEqual(len(g.files),11)
        self.assertEqual(g.missing,{'unknown.png'})
        self.assertNotIn('not-linked/5.png',g.files)
        self.assertIn('img/5.png',g.files)
        self.assertIn('data.json',g.files)
        self.assertNotIn('assets/data.json',g.files)
        self.assertNotIn('assets/secret.key',g.files)
        self.assertRaises(Problem,g.read,'not-linked/5.png')
        self.assertEqual(relative('a/b.html','../%E5%9B%BE.png?q=1#2'),'图.png')
        self.assertEqual(relative('a/b.html','../../c.png'),None)
        for raw in ('/.env','%2fusers/file.jpg','D:/data.json','file:///path','auth.json','%2e%2e%2fhidden.txt','credentials.json','//server/x','img/test:ads','COM1.png'):
            self.assertIsNone(relative('index.html',raw))
    def test_shared_script(self):
        (self.root/'assets/f.js').write_text("import('./module.js'); fetch('data.json');")
        (self.root/'assets/module.js').write_text('export default {}')
        (self.root/'more/r.html').write_text('<script src="../assets/f.js"></script>')
        (self.root/'more/data.json').write_text('{}')
        g=Graph(self.entry,1<<27)
        self.assertTrue({'data.json','more/data.json','assets/module.js'}<=g.files.keys())
        self.assertNotIn('assets/data.json',g.files)
    def test_markdown(self):
        p=self.root/'doc.md';p.write_text('![图](img/2.png) [查看](more/r.html)\n![图片][abc]\n[abc]: img/1.png','utf8')
        g=Graph(p,1000000)
        self.assertTrue({'img/2.png','more/r.html','img/1.png'}<=g.files.keys())
    def test_ticket(self):
        def q(mode,ticket='',grant='v1',**kw):
            return serve(self.entry,dict(manual=True,cid='C',bundle310=dict(mode=mode,ticket=ticket,**kw)),grant,90000000)
        index=q('index',sha=sha(self.entry.read_bytes()))
        key=index['ticket']
        args=dict(items=[dict(path='img/1.png',level='thumb')])
        self.assertRaises(Problem,q,'get',key,'v2',**args)
        self.assertRaises(Problem,q,'get',key,items=[dict(path='not-linked/5.png')])
        self.assertRaises(Problem,q,'get',key,items=[dict(path='../img/5.png')])
        part=q('get',key,**args)[0]
        self.assertEqual(Image.open(io.BytesIO(un64(part['body']))).width,220)
        self.assertEqual(part['sha'],sha(un64(part['body'])))
        (self.root/'img/1.png').write_bytes(b'x')
        self.assertRaisesRegex(Problem,'REF_CHANGED',q,'get',key,**args)
        self.assertRaisesRegex(Problem,'REF_CHANGED',q,'zip',key)
        q('close',key)
        self.assertRaises(Problem,q,'get',key,**args)
    def test_hardlink(self):
        os.link(self.root/'img/1.png',self.root/'img/alias.png')
        self.assertNotIn('img/alias.png',Graph(self.entry,9000000).files)
    def test_zip(self):
        def pack(name,raw=b'safe'):
            b=io.BytesIO()
            with zipfile.ZipFile(b,'w') as z:z.writestr(name,raw)
            return b.getvalue()
        for name in ['../a.md','a/../../x','/x','.git/x','A:/test','cookies.json','a/.env','a/auth.json']:
            self.assertRaises(Problem,delivery.read_zip,pack(name))
        files=delivery.web_files([webjobs.packaged('files.zip',pack('check/me.py'))])
        self.assertIn(b'check/me.py',webjobs.verified(files)[0][1])
        self.assertRaises(Problem,delivery.render,{'auth.json':b'x'})
        t=delivery.render({'x.py':b'print(1)','pic.png':b'bad','z.txt':b'c:/stuff'})
        self.assertNotIn(b'c:/stuff',t['Mesh-Index.txt'])
    def test_word(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('word/document.xml',"""<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
            <w:p><w:r><w:t>主</w:t><w:t>题</w:t></w:r><w:del><w:r><w:t>deleted</w:t></w:r></w:del></w:p>
            <w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>hidden</w:t></w:r><w:r><w:t>2026</w:t></w:r></w:p>
            </w:body></w:document>""")
            z.writestr('word/comments.xml','comments')
        self.assertEqual(delivery.word_text(b.getvalue()),'主题\n2026')
        a=[webjobs.packaged('report.docx',b.getvalue())]
        files=delivery.word_companion(a)
        self.assertEqual(a[0],files[0])
        self.assertEqual(delivery.word_companion(files),files)
        self.assertIn('主题\n2026',webjobs.verified(files)[1][1].decode())
        self.assertEqual(delivery.word_text(b'invalid'),'')
    def test_aliases(self):
        items=[webjobs.packaged('Sample-long-title-draft-v3.'+suffix,b'content') for suffix in ['pdf','docx']]
        items.append(webjobs.packaged('Sample-long-title-draft-v4.pdf',b'content-v4'))
        names=delivery.distinct_stems(items)
        assert len({Path(x['name']).stem for x in names})==len(names)
        assert all(len(Path(x['name']).stem)<=19 for x in names)
        assert [x['sha'] for x in names]==[x['sha'] for x in items]
        self.assertEqual(delivery.distinct_stems(names),names)
    def test_review(self):
        data={'index.html':self.entry.read_bytes(),'img/1.png':(self.root/'img/1.png').read_bytes()}
        row,info,groups=evidence399.package(1,{'report':'index.html','files':list(data)},data)
        self.assertFalse(groups)
        text=next(data for name,data in webjobs.verified(row) if 'Evidence' in name)
        self.assertIn(b'img/1.png',text)
        self.assertIn(b'unknown.png',text)
        self.assertNotIn(b'not-linked',text)
if __name__=='__main__':unittest.main()
