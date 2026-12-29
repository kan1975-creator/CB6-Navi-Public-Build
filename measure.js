'use strict';
const REFERENCE=[43.0621,141.3545,43.929917472316,141.67004025774];
rpc.exports.measure=function(candidate,oldShape){
 return new Promise((resolve,reject)=>Java.perform(function(){
  try{
          const F=Java.use('java.io.File'),R=Java.use('app.organicmaps.Cb6Runtime'),C=Java.use('app.organicmaps.Cb6EtaCache'),T=Java.use('app.organicmaps.Cb6TrafficArchive'),Q=Java.use('app.organicmaps.Cb6TrafficRequest'),V=Java.use('com.valhalla.valhalla.Valhalla'),E=Java.use('app.organicmaps.Cb6Engine'),Route=Java.use('app.organicmaps.Cb6ValhallaChoices$Route'),Uri=Java.use('android.net.Uri');
   const ctx=Java.use('android.app.ActivityThread').currentApplication().getApplicationContext();
   const dir=F.$new(ctx.getFilesDir(),'cb6-vh-50466133612');
   if(!dir.isDirectory()){
    const input=ctx.getAssets().open('CB6_ARM64_Runtime_50466133612.zip');
    try{R.importArchive(dir,input)}finally{input.close()}
   }
   const policy=ctx.getAssets().open('cb6_fare_policy_50466133612_v2.json');
   try{R.installFarePolicy(dir,policy)}finally{policy.close()}
   const base=C.prepare(dir);
   const cache=candidate?F.$new(ctx.getFilesDir(),'step96-copy'):base;
   if(!cache.isDirectory())throw Error('missing cache');
   const prep=C.prepare.overload('java.io.File');
   let hits=0;
   if(candidate)prep.implementation=function(d){
    if(String(d.getCanonicalPath())!==String(dir.getCanonicalPath()))throw Error('unexpected runtime');
    ++hits;return cache
   };
   let routes;
   try{routes=E.route(dir,...REFERENCE)}finally{if(candidate)prep.implementation=null}
   if(candidate&&!hits)throw Error('candidate cache unused');
   let ordinary=null;
   for(let i=0;i<routes.size();i++){
    const r=Java.cast(routes.get(i),Route);
    if(Number(r.role.value)===3){
     if(ordinary)throw Error('ambiguous role');
     ordinary={seconds:Number(r.seconds.value),metres:Number(r.metres.value),shape:String(r.shape.value)}
    }
   }
   const cfg=C.config(dir,cache,null);
   let a=null;
   try{
    a=V.$new(cfg.getCanonicalPath());
    function walk(shape){
     const body={costing:'auto',shape_match:'edge_walk',encoded_polyline:shape,units:'kilometers',
       filters:{action:'include',attributes:['edge.id','edge.length','edge.speed','node.elapsed_time']}};
     const t=JSON.parse(String(a.traceAttributesRaw(Q.withTime(JSON.stringify(body),false,false))));
     if(!t.edges||!t.edges.length||(t.alternate_paths||[]).length)throw Error('trace invalid');
     const ids=t.edges.map(e=>Number(e.id));
     const seconds=Number(t.edges[t.edges.length-1].end_node.elapsed_time);
     if(!ids.every(Number.isSafeInteger)||!(seconds>0))throw Error('trace data incomplete');
     return {ids,seconds}
    }
    const chosen=ordinary?walk(ordinary.shape):null;
    const fixed=oldShape?walk(oldShape):chosen;
    resolve({path:String(cache.getCanonicalPath()),ordinary,chosen,fixed,hits});
   }finally{if(a)a.close();cfg.delete()}
  }catch(e){reject(e)}
 }))
};