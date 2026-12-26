import {resolveSceneDescriptionDefaults} from '@genesis/three-runtime/coastal';
import {loadMtlxMaterial} from '@genesis/three-runtime';
import config from './render-defaults.json';
import previewLighting from './lighting.json';
import {loadModel as pad} from './models/8e7e54b7ec964c09832d37924c27fbd4/pad';
import {loadModel as post} from './models/8e7e54b7ec964c09832d37924c27fbd4/post';
import {loadModel as stone} from './models/8e7e54b7ec964c09832d37924c27fbd4/stone';
export default async function createScene({THREE,scene,resolveAsset,signal}:any){
 const renderDescription=resolveSceneDescriptionDefaults(config);
 if(renderDescription.environment)renderDescription.environment.lighting.ambientIntensity=previewLighting.allowMixed?previewLighting.ambientIntensity:0;
  const m0=await loadMtlxMaterial({file:'assets/materials/mtlx-fee6092d-a03e-4134-98dc-23d56dbf2082/source.mtlx',materialId:'mtlx-fee6092d-a03e-4134-98dc-23d56dbf2082',resolve:resolveAsset,signal});
  const m1=await loadMtlxMaterial({file:'assets/materials/mtlx-6e60fa6d-e0dd-44db-bd42-aec3ba381384/source.mtlx',materialId:'mtlx-6e60fa6d-e0dd-44db-bd42-aec3ba381384',resolve:resolveAsset,signal});
  const m2=await loadMtlxMaterial({file:'assets/materials/mtlx-de2f9e72-b4bb-4596-941d-4baa3580b52b/source.mtlx',materialId:'mtlx-de2f9e72-b4bb-4596-941d-4baa3580b52b',resolve:resolveAsset,signal});
 signal.throwIfAborted();
 const root=new THREE.Group(); root.name='HillCourt';scene.add(root);
 function place(name,loader,surface,x,y,z,sx=1,sy=1,sz=1,yaw=0){ const part=loader({'$unassigned':surface.material});part.name=name;part.position.set(x,y,z);part.scale.set(sx,sy,sz);part.rotation.y=yaw;root.add(part);part.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;}});}
 place('Court_12m',pad,m0,0,-0.12,0);
 place('TrainingPost',post,m1,-0.32,0.8,-0.52);
 place('RearStone_L',stone,m2,-2.65,0.40,-3.3,1.1,0.72,0.9,0.32);
 place('RearStone_C',stone,m2,-0.6,0.70,-4.3,1.35,1.14,0.85,-0.55);
 place('RearStone_R',stone,m2,2.45,0.31,-3.8,1.22,0.55,0.83,0.76);
 return {renderDescription,previewLighting,cameras:[{"id":"hero","label":"前场斜视","position":[3.2,8.8,14.1],"target":[0,0,-0.3],"fov":42,"photography":{"version":1,"shot":"architecture","body":"alexa-35","lens":"sp25","film":"neutral","focusDistance":15,"tStop":8}},{"id":"bird","label":"总览","position":[0,17,7],"target":[0,0,0],"fov":48}],defaultCamera:'hero',update(){},dispose(){root.removeFromParent();root.traverse(o=>{if(o.isMesh)o.geometry.dispose()});for(const m of [m0,m1,m2])m.material.dispose();}};
}
