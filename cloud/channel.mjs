// Optional binding on the two publisher-operated deployments only. Never pass
// along the original HTTP request, install selector, device or network address.
export async function officialUpdate(env,part,method,fallback){
  const binding=env.MESH_RELEASES;
  const android=/^(?:Mesh|FAM-Kiwi)-(?:\d{1,4}\.){1,2}\d{1,4}\.apk$/.test(part);
  if(!binding||!android&&!/^(?:stable314|win314-[0-7])\.bin$/.test(part))return fallback();
  let reason='offline';
  try{
    const feed=binding.get(binding.idFromName('stable'));
    const r=await feed.fetch('https://updates.internal/'+(android?'android39.bin':part),{method});
    if(r.ok||r.status===404)return r;
    reason=r.headers.get('X-Mesh-Feed')||reason;
  }catch{}
  // Self-hosts retain their original release. On a cold start the hosted
  // deployments can still serve their last bundled signed packages.
  const original=await fallback();
  const h=new Headers(original.headers);
  h.set('X-Mesh-Feed','bundled-'+reason);
  return new Response(original.body,{status:original.status,headers:h});
}
