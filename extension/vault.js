'use strict';
async function slot(data){
 return new Promise((resolve,reject)=>{
   const req=indexedDB.open('fam-parcel',1);
   req.onupgradeneeded=()=>req.result.createObjectStore('box');req.onerror=()=>reject(req.error);
   req.onsuccess=()=>{let db=req.result,t=db.transaction('box',data===undefined?'readonly':'readwrite'),s=t.objectStore('box');
     let x=data===undefined?s.get('pending'):data===null?s.delete('pending'):s.put(data,'pending');
     t.oncomplete=()=>{db.close();resolve(x.result)};t.onabort=()=>reject(t.error)
   }
 })
}
async function discard(){await chrome.storage.session.remove(['parcelKey','expires']);await slot(null);await chrome.alarms.clear('expire')}
async function expireBox(){if(!((await chrome.storage.session.get('expires')).expires>Date.now()))await discard()}
async function loadPacket(){
 await expireBox();let d=await slot();if(!d)return null;
 const raw=(await chrome.storage.session.get('parcelKey')).parcelKey;
 if(!raw)return null;
 const key=await crypto.subtle.importKey('raw',new Uint8Array(raw),'AES-GCM',false,['decrypt']);
 const doc=JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:d.iv},key,d.blob)));
 if(doc.expires<=Date.now()){await discard();return null}
 return doc
}
async function savePacket(p){
 if(p.expires<=Date.now()||p.expires>Date.now()+1800000)throw Error('这次准备已过期。');
 let iv=crypto.getRandomValues(new Uint8Array(12)),raw=crypto.getRandomValues(new Uint8Array(32));
 const key=await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt']);
 let blob=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,new TextEncoder().encode(JSON.stringify(p)));
 await chrome.storage.session.set({parcelKey:[...raw],expires:p.expires});await slot({iv,blob});
 await chrome.alarms.create('expire',{when:p.expires})
}
