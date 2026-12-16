import {initializeApp} from "https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js";
import {getAuth, signInAnonymously} from "https://www.gstatic.com/firebasejs/13.5.1/firebase-auth.js";
import {getFirestore, doc, collection, setDoc, updateDoc, getDoc, deleteDoc,
  onSnapshot, serverTimestamp} from "https://www.gstatic.com/firebasejs/13.5.1/firebase-firestore.js";

const CHUNK = 480000;
let ready, db, owner, lastSeen = 0, latestState;
const offline = "Mac 后台暂未连接，请稍后重试 / Mac backend is offline. Try again shortly.";
function bytes(encoded) {
  return Uint8Array.from(atob(encoded), value => value.charCodeAt(0));
}
async function initialize() {
  const response = await fetch(new URL("cloud-config.json", import.meta.url));
  if (!response.ok) throw new Error("Firebase 尚未配置 / Firebase setup is pending");
  const app = initializeApp(await response.json());
  const auth = getAuth(app);
  await auth.authStateReady();
  owner = (auth.currentUser || (await signInAnonymously(auth)).user).uid;
  db = getFirestore(app);
  await new Promise((resolve, reject) => {
    onSnapshot(doc(db,"workHomeSystem","worker"), snapshot => {
      lastSeen = snapshot.data()?.seen || 0;
      resolve();
    },reject);
  });
  onSnapshot(doc(db,"workHomeStates",owner), async snapshot => {
    if (snapshot.exists()) {
      const data = snapshot.data();
      const text = data.encoding === "gzip" ? await new Response(new Blob([bytes(data.payload)])
        .stream().pipeThrough(new DecompressionStream("gzip"))).text() : data.payload;
      latestState = JSON.parse(text);
    }
  },error => console.error("Workspace synchronization failed",error));
}
function waitForResult(reference) {
  return new Promise((resolve,reject) => {
    let reading = false;
    const timer = setTimeout(() => {
      stop();
      reject(new Error("操作仍可能在处理中，请核对后重试 / Request timed out. Verify before retrying."));
    },180000);
    const stop = onSnapshot(reference, async snapshot => {
      const result = snapshot.data();
      if (result?.state !== "done" || reading) return;
      reading = true;
      clearTimeout(timer);
      stop();
      try {
        const chunks = [];
        for (let i=0;i<result.responseParts;i++) {
          const part = await getDoc(doc(reference,"output",String(i).padStart(4,"0")));
          if (!part.exists()) throw new Error("响应不完整，请重试 / Incomplete response");
          chunks.push(bytes(part.data().data));
        }
        resolve(new Response(new Blob(chunks,{type:result.contentType}),{
          status:result.code,headers:{"Content-Type":result.contentType}}));
        // Remove only the completed request and its transfer chunks after it has been read.
        const parts = [];
        for (let i=0;i<result.parts;i++) parts.push(doc(reference,"input",String(i).padStart(4,"0")));
        for (let i=0;i<result.responseParts;i++) parts.push(doc(reference,"output",String(i).padStart(4,"0")));
        await Promise.all(parts.map(part=>deleteDoc(part)));
        await deleteDoc(reference);
      } catch(error) { reject(error); }
    },error=>{clearTimeout(timer);reject(error);});
  });
}
async function request(path, options={}) {
  ready ||= initialize().catch(error=>{ready=null;throw error;});
  await ready;
  if (Date.now()/1000-lastSeen>150) throw new Error(offline);
  if (path === "status" && latestState) return Response.json(latestState);
  const encodedRequest = new Request("https://work-home.invalid/",options);
  const buffer = new Uint8Array(await encodedRequest.arrayBuffer());
  if (buffer.length>15000000) throw new Error("上传文件过大 / Upload too large");
  let binary = "";
  for (let i=0;i<buffer.length;i+=16384) binary += String.fromCharCode(...buffer.subarray(i,i+16384));
  const encoded = btoa(binary);
  const parts = Math.ceil(encoded.length/CHUNK);
  const reference = doc(collection(db,"workHomeRequests"));
  await setDoc(reference,{owner,state:"uploading",method:options.method || "GET",path,
    contentType:encodedRequest.headers.get("content-type") || "application/json",parts,createdAt:serverTimestamp()});
  for (let i=0;i<parts;i++) await setDoc(doc(reference,"input",String(i).padStart(4,"0")),
    {data:encoded.slice(i*CHUNK,(i+1)*CHUNK)});
  await updateDoc(reference,{state:"queued"});
  return waitForResult(reference);
}
window.WorkHomeCloud = {request};
if (location.origin === "https://funjohn7.github.io") {
  const script = document.createElement("script");
  script.src = new URL("app.js?v=whatsapp-trip-draft-5", import.meta.url);
  document.head.append(script);
}
