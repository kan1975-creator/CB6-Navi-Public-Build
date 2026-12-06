import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import {Protocol} from 'pmtiles';
import {buildLayers,regulationSource} from './src/regulation';
import {syncCamera} from './camera-sync';
maplibregl.addProtocol('pmtiles',new Protocol().tile);
const map=new maplibregl.Map({container:'map',style:{version:8,sources:{},layers:[],sprite:[{id:'reg',url:location.origin+'/sprite'}]},interactive:false,attributionControl:false,fadeDuration:0});
let pending:number[]|undefined;
let loaded=false;
function update(sample:number[]){
  if(!loaded){pending=sample;return;}
  syncCamera(map,sample,window.devicePixelRatio);
  // CoMaps metric ruler chooses the first label strictly greater than the measured distance.
  // At 200m measured distance the next label is 500m: hide from this boundary.
  const show=Number.isFinite(sample[4]) && sample[4]>=0 && sample[4]<200;
  for(const layer of buildLayers().filter(l=>l.id.startsWith('signal-')))map.setLayoutProperty(layer.id,'visibility',show?'visible':'none');
}
(window as any).cb6Camera=update;
map.once('load',()=>{
  map.addSource('reg',regulationSource({pmtiles_url:location.origin+'/regulation.pmtiles'} as any));
  for(const l of buildLayers().filter(l=>l.id.startsWith('signal-')))map.addLayer({id:l.id,source:'reg',...l.spec,layout:{...l.spec.layout,visibility:'none'}} as any);
  loaded=true;if(pending)update(pending);
});
