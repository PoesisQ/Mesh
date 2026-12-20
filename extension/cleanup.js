importScripts('vault.js');
chrome.alarms.onAlarm.addListener(a=>{if(a.name==='expire')expireBox()});
chrome.runtime.onStartup.addListener(()=>expireBox());
importScripts('worker32.js');
