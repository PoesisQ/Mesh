"""Regression cases for answered questions, review folders and read-only journal history."""
import json, unittest, tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import decisions395 as d, evidence399 as e, review397 as review, webjobs as web, webhistory3102 as hist
from native import Problem

def ask(k='a', labels=('A','B')):
    return dict(type='agentMessage',id=k,questions=[dict(title=x,options=['one','two'])for x in labels])

def reply(k='a',i=0,answer='a',src='request_user_input_async'):
    value=dict(questionItemId=json.dumps([src,k,i]),answer=answer)
    return dict(type='userMessage',content=[dict(type='text',text='<send_user_message_question_reply>\n'+json.dumps([value])+'\n</send_user_message_question_reply>')])

def left(*items):
    val=d.last395('tid',dict(status='completed',id='turn',items=list(items)))
    return [v['question'] for v in (val or {}).get('questions',[])]

class Answer(unittest.TestCase):
    def test_same_turn(self):
        self.assertEqual(left(ask(),reply(),reply(i=1),dict(type='agentMessage',text='done')),[])
    def test_one_left(self):
        self.assertEqual(left(ask(),reply(i=1)),['A'])
    def test_another_call_same_words(self):
        self.assertEqual(left(ask(),ask('b'),reply(),reply(i=1)),['A','B'])
    def test_no_false_clear(self):
        self.assertEqual(left(ask(),reply('b'),reply(src='other'),reply(i=True),reply(i=7),reply(answer=None)),['A','B'])
    def test_embedded(self):
        m=reply();m['content'][0]['text']='Quote '+m['content'][0]['text']
        self.assertEqual(left(ask(),m),['A','B'])
    def test_actual_questions_survive_final(self):
        self.assertEqual(left(reply(),ask(),dict(type='agentMessage',text='I still need an answer')),['A','B'])
    def test_invalid(self):
        self.assertEqual(left(ask(),dict(type='userMessage',content=[dict(type='text',text='<send_user_message_question_reply>?</send_user_message_question_reply>')])),['A','B'])

class Manifest(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td).resolve();key='c'*32;folder=base/e.folder(key,0)
            (folder/'.work').mkdir(parents=True)
            (folder/'.work'/'finaltext.json').write_bytes(b'{"title":"test"}')
            (folder/'.work'/'scratch.txt').write_bytes(b'ignore')
            (folder/e.MANIFEST).write_text(json.dumps(dict(report='.work/finaltext.json',files=['.work/finaltext.json'])),'utf8')
            m,fs=e.collect(base,key,0)
            self.assertEqual(list(fs),['.work/finaltext.json'])
            self.assertEqual(web.verified(e.package(0,m,fs)[0])[0][1],b'{"title":"test"}')
    def test_hidden_and_traversal(self):
        for bad in ['.work/../x','dir/.work/x','.work/.secret','../x','.env','.git/config','.work/credentials.json','.work/.env','.work','/.work/zip']:
            with self.assertRaises(Problem,msg=bad):e._parts(bad)
    def test_deduplicate(self):
        text='[view](/D:/project/abc.md)'
        a=web.packaged('最近答复.md',text.encode())
        b=review.latest(text,0)
        self.assertEqual(web.verified(review.clean_summary3102([a,b])),[('Agent-Result-0.md',b'[view]')])
        self.assertEqual(review.clean_summary3102([a,b],True),[])
    def test_manual_attachment(self):
        f=web.packaged('最近答复.md',b'Keep user attachment')
        fs=[f,review.latest('body',0)]
        self.assertEqual(review.clean_summary3102(fs),fs)
        with self.assertRaises(Problem):review.clean_summary3102(fs,True)

class Journal(unittest.TestCase):
    def setUp(self):
        row=dict(id='f'*32,url='https://gemini.google.com/app/c1234500',site='Gemini',rev=3,phase='received',auto='aa',profile34='p',created=100,changed=105,prompt='hello',text='world',review397=dict(chat='chat'),delivery='receipt',returned=[],items=[])
        self.row=row
        self.route=dict(id='aa',profile='p',url=row['url'],enabled=True,readers3102=['same'])
        self.j=SimpleNamespace(rows={row['id']:row},node=SimpleNamespace(chats={'chat':{'title':'Native'}},find=lambda _:dict(state='done')),automatic=SimpleNamespace(routes={'aa':self.route},peers396=lambda r:['same','other'],readers316=lambda r:r['readers3102']),parts=Mock())
        self.query=dict(id=row['id'],route='aa')
    def test_metadata(self):
        before=json.dumps(self.row)
        view=hist.history(self.j,{})[0]
        self.assertNotIn('answer',view)
        self.assertEqual(view['name'],'Native')
        self.assertEqual(view['deliveryState'],'done')
        self.assertEqual(hist.history(self.j,self.query)['answer'],'world')
        self.assertEqual(json.dumps(self.row),before)
        self.j.parts.assert_not_called()
    def test_file_based_reply(self):
        text='Review '*6000
        self.row['text']=''
        self.j.parts.return_value=[web.packaged('Kiwi-answer-ffffffff.md',text.encode())]
        self.assertEqual(hist.history(self.j,self.query)['answer'],text.strip())
    def test_peer(self):
        data=hist.history(self.j,self.query,'same')
        self.assertEqual(data['answer'],'world')
        for k in ('url','chat','fullPrompt','name','sources'):self.assertNotIn(k,data)
        with self.assertRaises(Problem):hist.history(self.j,self.query,'other')
        self.route['enabled']=False
        with self.assertRaises(Problem):hist.history(self.j,self.query,'same')
    def test_profile_mismatch(self):
        self.row['profile34']='other'
        with self.assertRaises(Problem):hist.history(self.j,self.query,'same')
    def test_draft_private(self):
        self.row['phase']='after397'
        with self.assertRaises(Problem):hist.history(self.j,self.query,'same')
if __name__=='__main__':unittest.main()
