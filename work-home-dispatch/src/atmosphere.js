import {
  WebGLRenderer, Scene, OrthographicCamera, BufferGeometry,
  Float32BufferAttribute, PointsMaterial, Points
} from "three";

const container = document.querySelector("#atmosphere");
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
if (container && !reduceMotion.matches) {
  try {
    const renderer = new WebGLRenderer({alpha:true, antialias:true, powerPreference:"low-power"});
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
    container.append(renderer.domElement);
    const scene = new Scene();
    const camera = new OrthographicCamera(-1,1,1,-1,0.1,10);
    camera.position.z = 3;
    const count = 84;
    const positions = new Float32Array(count * 3);
    const geometry = new BufferGeometry().setAttribute("position",new Float32BufferAttribute(positions,3));
    scene.add(new Points(geometry,new PointsMaterial({color:"#9dc8ff",size:3.2,sizeAttenuation:false,transparent:true,opacity:.65})));
    let frame;
    function draw(ms) {
      const t = ms / 1000;
      for (let i=0;i<count;i++) {
        const x = i / count * 2 - 1;
        const lane = i % 3;
        positions[i*3] = x;
        positions[i*3+1] = Math.sin(x*4.1 + t*.54 + lane*.62)*.32 + lane*.14 - .14;
      }
      geometry.attributes.position.array.set(positions);
      geometry.attributes.position.needsUpdate = true;
      renderer.render(scene,camera);
      frame = requestAnimationFrame(draw);
    }
    new ResizeObserver(()=>{
      const {width,height}=container.getBoundingClientRect();
      if(width && height)renderer.setSize(width,height,false);
    }).observe(container);
    new IntersectionObserver(([entry])=>{
      cancelAnimationFrame(frame);
      if(entry.isIntersecting)frame=requestAnimationFrame(draw);
    }).observe(container);
  } catch {
    // The CSS header remains available when WebGL is disabled.
  }
}
