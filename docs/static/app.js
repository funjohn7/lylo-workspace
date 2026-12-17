"use strict";
const words = {
  directionLabel:["行程方向","Trip direction"],
  connectLocal:["打开本机完整版","Open the local workspace"],
  pagesOffline:["GitHub 提供源码展示。请在运行后台的电脑上打开完整版。","GitHub hosts the source and interface. Open the full workspace on the computer running its backend."],
  lightTheme:["白天模式","Light mode"], darkTheme:["夜晚模式","Dark mode"],
  searchContacts:["搜索司机资料","Search driver details"], noContacts:["没有符合条件的司机资料。","No matching driver records."],
  confirm:["确认草稿","Confirm draft"], confirmed:["草稿已确认，尚未发送","Draft confirmed and ready to send"],
  localPassengerDraft:["在本机工作台打开，自动读取乘客姓名和电话","Open the local workspace to fill passenger names and phone numbers"],
  poolReview:["查看拼车建议","Review pooling suggestions"],
  poolTitle:["拼车建议","Pooling recommendation"],
  poolVehicles:["把乘客转到接收车辆","Move passengers to the receiving vehicle"],
  poolSeats:["接收车辆可用的乘客座位数","Passenger seats in the receiving vehicle"],
  poolConfirm:["确认拼车并重算路线","Confirm pooling and replan"],
  poolScope:["确认后更新工作台中的行程分配和路线。请在 Morpheus 同步司机分配。","Confirmation updates trips and routes in this workspace. Update the driver assignment in Morpheus."],
  poolDone:["拼车已应用，路线已重算","Pooling applied and routes replanned"],
  poolWorking:["正在重算拼车路线…","Replanning pooled trips…"],
  templateFormat:["编辑模板格式","Edit template format"],
  templateFields:["保留方括号内的字段名，套用时会自动填入行程资料。","Keep the field names in brackets to insert trip details."],
  checkTemplateFields:["请填写草稿中剩余的方括号字段。","Fill in the remaining bracketed fields in the draft."],
  templates:["消息模板","Message templates"], templateName:["模板名称","Template name"],
  applyTemplate:["套用到草稿","Apply to draft"], saveTemplate:["保存模板修改","Save template changes"],
  newTemplate:["另存为新模板","Save as new template"], templateSaved:["模板已保存到当前浏览器。","Template saved in this browser."],
  templateFailed:["模板未能保存，请检查浏览器存储设置。","Could not save template. Check browser storage settings."],
  chooseTemplate:["选择模板","Choose a template"],
  templateHelp:["选择模板即载入草稿。核对并修改乘客信息后，可保存模板并确认发送。模板保存在当前浏览器。","Selecting a template loads the draft. Check and edit passenger details, save the template, then confirm to send. Templates are stored in this browser."],
  draftText:["WhatsApp 草稿","WhatsApp draft"], importLink:["从 Excel 链接导入","Import from Excel link"],
  importNow:["导入","Import"], addContact:["新增司机资料","Add driver"], driverName:["司机姓名","Driver name"],
  edit:["编辑","Edit"], save:["保存","Save"], mapSetup:["地图设置","Map setup"],
  googleConsole:["打开 Google Cloud 凭据页","Open Google Cloud credentials"],
  upload:["上传司机 Excel","Upload driver Excel"], importing:["正在导入司机资料…","Importing driver details…"],
  imported:["已存储","Stored"], matchedNumbers:["已匹配司机","Matched drivers"], conflicts:["号码冲突或无效","Conflicting or invalid numbers"],
  fromExcel:["号码来自 Ops Excel","Number from Ops Excel"], contactDetails:["司机 Excel 资料","Driver Excel details"],
  previous:["上一页","Previous"], next:["下一页","Next"],
  routePreview:["路线截图","Route snapshot"], enlargeSnapshot:["放大路线截图","Enlarge route snapshot"],
  copyImage:["复制地图截图","Copy map snapshot"], copyCard:["复制停靠图","Copy stop card"],
  imageCopied:["图片已复制，可直接粘贴到 WhatsApp。","Image copied. Paste it into WhatsApp."],
  imageSaved:["浏览器剪贴板不可用，已下载 PNG。","Clipboard unavailable. Downloaded the PNG."],
  imageError:["图片生成失败，请重试截图。","Could not create the image. Retry the capture."],
  history:["历史行程","Past trips"], historicalRoute:["历史路线按 Morpheus 的接送地点和排班时间重建","Historical route reconstructed from Morpheus stops and scheduled times"], tripCompleted:["已完成","Completed"], tripRecorded:["已记录","Recorded"],
  title:["司机路线规划","Driver route planner"], window:["一小时窗口 · 新加坡时间","One-hour window · Singapore time"],
  delayBuffer:["预计延误（分钟）","Expected delay (minutes)"],
  scheduleConflict:["后续行程冲突","Pickup schedule conflict"],
  scheduledPickup:["原定接车","Scheduled pickup"], estimatedAvailable:["预计可接车","Estimated ready for pickup"],
  previousRun:["上一班结束过晚","Previous run ends too late"],
  laterRun:["插入后赶不上下一班","Insertion would miss the next pickup"],
  scheduledRunRisk:["预计赶不上下一班","Estimated to miss the next pickup"],
  scheduleNotice:["以下班次仍有接车冲突，请调整安排。","The following runs still have pickup conflicts. Review these assignments."],
  scheduleOnly:["仅按排班结束时间预估。换地点接车还可能需要额外车程。","Estimate based on scheduled finish times. Travel to the next pickup may take additional time."],
  noSafeDropoff:["当前条件下没有能衔接接车的方案。尚未更新路线。","No option fits the pickup schedule under these conditions. The route has not been updated."],
  rerouteAll:["重新比较所有司机","Replan with all drivers"],
  safeAlternatives:["以下是已重新比较、能衔接接车的方案。","Replanning found the following options that fit the pickup schedule."],
  addDropoff:["新增下车点","Add drop-off"], postal:["新加坡邮编","Singapore postal code"],
  departure:["接车日期与时间（可选，SGT）","Pickup date and time (optional, SGT)"],
  compareDropoff:["比较司机","Compare drivers"], comparingDropoff:["正在比较道路时间和接车安排…","Comparing drive times and pickup schedules…"],
  selectedScope:["只比较已勾选且尚未出发的行程。","Compare selected drivers’ upcoming runs."],
  allScope:["比较此时段所有尚未出发的行程。","Compare all upcoming runs in this window."],
  recommended:["推荐司机","Recommended driver"], addedTime:["预计增加行驶时间","Estimated extra driving time"],
  nextPickup:["下一批接车","Next pickup"], applyDropoff:["应用到路线","Apply to route"],
  unverifiedDropoff:["部分插入方案未能取得道路估算。","Some insertion options could not be estimated."],
  estimatesFromRoutes:["道路时间来自 Google Routes。","Drive times from Google Routes."],
  estimatesFromMaps:["道路时间为 Google Maps 当前显示的估算。","Estimates use the drive times currently shown by Google Maps."],
  localDropoff:["仅更新工作台路线。","Updates the workbench route."],
  insertion:["已加入额外下车点","Extra drop-off added"],
  load:["读取行程","Load trips"], planSelected:["规划所选司机","Plan selected"], planAll:["一键规划全部","Plan all drivers"],
  drivers:["司机名单","Drivers"], search:["搜索司机或车牌","Search drivers or plates"], activeOnly:["有行程","With trips"],
  selectAll:["全选司机","Select all drivers"], selectDriver:["选择司机","Select driver"], connected:["Morpheus 已连接","Morpheus connected"],
  disconnected:["Morpheus 待读取","Morpheus not loaded"], reading:["正在读取行程和司机名单…","Reading trips and drivers…"],
  planning:["正在规划司机路线…","Planning driver routes…"], sending:["正在通过 WhatsApp 发送…","Sending via WhatsApp…"],
  working:["正在处理，请稍候…","Processing. Please wait…"], none:["这个时段没有匹配的司机。","No matching drivers in this window."],
  noData:["选择一小时窗口以读取行程。","Select a one-hour window to load trips."],
  noDriver:["选择司机查看路线","Select a driver to view the route"], noPlan:["该司机的路线待规划","This driver’s route is ready to plan"],
  noTrips:["该司机在这个时段没有行程。","This driver has no trips in this window."], plan:["规划该司机","Plan this driver"],
  trips:["趟行程","trips"], matched:["位司机有行程","drivers with trips"], excluded:["趟缺司机或地址","trips missing driver or address"],
  changed:["时间已修改，请重新读取行程。","The window changed. Reload trips."],
  road:["Google 道路时间优化","Optimized using Google road travel times"], heuristic:["Google 道路时间近似优化","Estimated optimization using Google road travel times"],
  schedule:["按 Morpheus 计划时间排站","Stops ordered by Morpheus schedule"], segment:["第","Segment"],
  capturesReady:["截图已完成","Route images ready"], capturesFailed:["截图失败","Failed captures"],
  map:["Google Maps 路线","Google Maps route"], mapLoading:["截图正在后台准备…","Preparing this snapshot in the background…"], captureError:["路线截图暂不可用","Route screenshot unavailable"], retry:["重新截图","Retry capture"],
  mapHelp:["可点击「打开 Google Maps」，查看这个分段的实际道路。","Open Google Maps to view the actual driving route for this segment."],
  openMap:["打开 Google Maps","Open Google Maps"], copy:["复制 Google Maps 链接","Copy Google Maps links"],
  copied:["已复制该司机全部分段链接","Copied all route links for this driver"], copyError:["剪贴板不可用，请手动复制以下链接。","Clipboard unavailable. Copy the links manually."], close:["关闭","Close"],
  pickup:["接车","Pickup"], drop:["下车顺序","Drop-off sequence"], phone:["司机 WhatsApp 号码","Driver’s WhatsApp number"],
  recipient:["WhatsApp 收件号码","WhatsApp recipient"],
  saveRecipientHelp:["确认草稿时会把新号码保存到司机资料库。","Confirming the draft saves the new number to the driver directory."],
  savePhone:["保存号码","Save number"], phoneSaved:["司机号码已保存。","Driver number saved."],
  historicalPhoneHelp:["历史行程仍可保存号码。","You can still save the driver’s number for a past trip."],
  recipientSaved:["新号码已保存，草稿已确认。","New number saved. Draft confirmed."],
  enterRecipient:["请输入已核对的收件号码。","Enter the verified recipient number."],
  candidates:["Excel 候选号码，待核对","Excel candidates, verification needed"],
  driverPhone:["司机电话","Driver phone"], noDriverPhone:["暂无号码","No number on file"],
  missingPhone:["司机资料表缺少已匹配的号码，请先维护司机资料。","Add a matched number in Driver Excel details before sending."], identity:["司机身份待核对","Driver identity needs verification"],
  send:["发送 WhatsApp","Send WhatsApp"], sent:["已发送","Sent"], failed:["草稿打开失败，请核对后重试。","Could not open the draft. Verify and retry."],
  unknown:["发送结果待核对，请查看 WhatsApp。","Send result unconfirmed. Check WhatsApp."],
  conflict:["预计无法赶上下次接车，需先调整安排。","Estimated to miss the next pickup. Adjust the schedule before sending."],
  unverified:["多批接车之间的行驶时间尚未核验。","Travel time between pickup batches is unverified."],
  expired:["历史路线仅供参考。","Past route for reference."],
  historicalSelected:["比较所选司机在历史时段的行程。","Compare selected drivers’ trips in this past window."],
  historicalAll:["比较历史时段内所有司机的行程。","Compare all drivers’ trips in this past window."],
  openOwnWhatsApp:["打开 WhatsApp 网页版","Open WhatsApp Web"],
  confirmBeforeSend:["请先确认草稿。","Confirm the draft first."], routeError:["Google 路线计算失败，请检查地址或 Routes 配置。","Google route calculation failed. Check the address or Routes configuration."],
  routeSetup:["道路优化等待 Google Routes 配置。","Google Routes setup is needed for road-time optimization."],
  unknownError:["请求失败，请检查窗口和网络连接。","Request failed. Check the browser and network connection."],
  noPhoneLogin:["WhatsApp 会话需要重新授权","WhatsApp session needs authorization"],
  opened:["已打开 WhatsApp 网页版，请核对收件人和草稿后发送。","WhatsApp Web opened. Check the recipient and draft before sending."],
  cancelled:["已取消打开 WhatsApp。","Opening WhatsApp was cancelled."],
  whatsappFailed:["未能准备 WhatsApp 草稿。","WhatsApp draft could not be prepared."],
  moreDrivers:["显示更多司机","Show more drivers"],
  linkingWhatsApp:["正在打开 WhatsApp 网页版…","Opening WhatsApp Web…"],
  phoneProfileBusy:["WhatsApp 专用浏览器被占用。请完成扫码并关闭授权窗口后再发送。","The dedicated WhatsApp browser is in use. Finish linking WhatsApp and close the sign-in window before sending."],
  noSourceLogin:["Morpheus 会话需要重新授权","Morpheus session needs authorization"]
};
const get = id => document.getElementById(id);
let lang = localStorage.getItem("work-home-lang") === "en" ? 1 : 0;
const say = key => words[key]?.[lang] || key;
const errText = value => {
  if (value?.includes("关闭占用专用配置的窗口")) return say("phoneProfileBusy");
  if (value?.includes(" / ")) return value.split(" / ")[lang];
  if (value === words.noPhoneLogin[0]) return say("noPhoneLogin");
  if (value === words.noSourceLogin[0]) return say("noSourceLogin");
  return lang && /[\u3400-\u9fff]/.test(value || "") ? say("unknownError") : value;
};
const element = (tag, content, parent, className) => {
  const item = document.createElement(tag);
  item.textContent = content || "";
  if (className) item.className = className;
  parent.append(item);
  return item;
};
function button(parent,key,handler,disabled=false,style="") {
  const item = element("button",say(key),parent,style);
  item.type = "button";
  item.disabled = disabled;
  item.onclick = handler;
  return item;
}
const start = get("start");
const direction = get("direction");
const local = new Date(Date.now() + 8 * 3600000);
local.setUTCMinutes(0,0,0);
start.value = local.toISOString().slice(0,16);
let state = {}, pending = false, selected = new Set(), focus = "", segment = 0, problem = "", feedback = "";
let pendingPlanReview = null, scheduleReview = [];
const drafts = new Map();
const templateStorageKey = "work-home-message-templates-v1";
const slsFormat = "[Time] SLS [Direction] Manual\n\nName: [Passenger name]\nHP: [Passenger phone]\nDrop-Off: [Postal code]\n\nTotal: [Pax] Pax";
const tripFields = /\[(Time|Direction|Passenger name|Passenger phone|Postal code|Pax)\]/g;
function fillTripTemplate(template, driver, link) {
  if (template.id !== "sls-manual") return template.message;
  const trips = driver.trips.filter(trip=>link.trip_refs
    ? link.trip_refs.some(ref=>ref[0] === trip.at && ref[1] === trip.pickup && ref[2] === trip.dropoff)
    : trip.at === link.at && trip.pickup === (link.pickup || link.stops[0]) && link.stops.slice(1).includes(trip.dropoff));
  const [hour,minute] = link.at.slice(11,16).split(":").map(Number);
  const time = (hour % 12 || 12) + String(minute).padStart(2,"0") + (hour < 12 ? "am" : "pm");
  return (trips.length ? trips : [{}]).map(({passenger = {},at = link.at})=>{
    const [h,m] = at.slice(11,16).split(":").map(Number);
    const pickupTime = (h % 12 || 12) + String(m).padStart(2,"0") + (h < 12 ? "am" : "pm");
    const fields = {"Time":pickupTime,"Direction":(state.direction || "work_to_home") === "home_to_work" ? "IB" : "OB","Passenger name":passenger.name,"Passenger phone":passenger.phone,
      "Postal code":passenger.postal,"Pax":passenger.count};
    return template.message.replace("SLS OB Manual","SLS [Direction] Manual").replace(tripFields,(token,field)=>fields[field] || token);
  }).join("\n\n");
}
const defaultTemplates = [
  {id:"sls-manual",name:"SLS OB Manual",message:slsFormat},
  {id:"manual-dropoff",name:"Manual Drop-Off",message:"[Time] [Pickup] OB Manual\n\nName: [Passenger name]\nHP: [Passenger phone]\nDrop-Off: [Postal code]\n\nTotal: [Pax] Pax"},
  {id:"route-notice",name:"Route Notice",message:"Hi, this is Lylo Transport Operator.\n\nYour pick up time is [Time].\nPick-Up: [Pickup]\nDrop-Off: [Drop-off]\nGoogle Maps: [Route link]"}
];
let messageTemplates;
try {
  const saved = JSON.parse(localStorage.getItem(templateStorageKey));
  messageTemplates = Array.isArray(saved) && saved.length && saved.every(item=>
    typeof item.id === "string" && typeof item.name === "string" && typeof item.message === "string")
    ? saved : defaultTemplates.map(item=>({...item}));
  messageTemplates = messageTemplates.map(item=>{
    if (item.id !== "sls-manual" || item.message.startsWith("[Time]")) return item;
    const message = item.message.replace(/^\d{3,4}(?:am|pm)(?= SLS OB Manual)/i,"[Time]")
      .replace(/^Name:.*$/m,"Name: [Passenger name]").replace(/^HP:.*$/m,"HP: [Passenger phone]")
      .replace(/^Drop-Off:.*$/m,"Drop-Off: [Postal code]").replace(/^Total:.*$/m,"Total: [Pax] Pax");
    return {...item,message};
  });
} catch { messageTemplates = defaultTemplates.map(item=>({...item})); }

const roster = () => state.roster || [];
function driverEds(row) {
  if (row.eds) return row.eds;
  const match = (row.id + " " + row.name).match(/\beds[\s_-]*\d+\b/i);
  return match ? match[0].toUpperCase() : "—";
}
const locked = () => pending || state.busy;
const validWindow = () => state.start?.slice(0,16) === start.value && (state.direction || "work_to_home") === direction.value;
const routeAllowed = () => !locked() && validWindow();
const publicSite = location.origin === "https://funjohn7.github.io";
const localOrigin = "http://127.0.0.1:8767";
const localDraftRequest = new URLSearchParams(location.hash.slice(1));
const requestedWindow = localDraftRequest.get("draftWindow");
const requestedDriver = localDraftRequest.get("driver");
const requestedDirection = localDraftRequest.get("direction");
function selectRequestedDriver(data) {
  return requestedDriver && data.start?.slice(0,16) === requestedWindow &&
    data.roster?.some(row=>row.id === requestedDriver) ? requestedDriver : "";
}
const apiUrl = path => "/api/work-home/" + path;
const requestHeaders = () => ({"X-Work-Home":"1"});
function pagesControls() {
  get("pagesConnection").hidden = true;
  get("connectPages").textContent = say("connectLocal");
  get("pagesHelp").textContent = say("pagesOffline");
}
get("connectPages").onclick = ()=>location.assign(localOrigin + "/");

const mapCaptures = new Map();
let activeMapDownloads = 0, mapView = null;
async function api(path, data) {
  const options = {headers:requestHeaders(),cache:"no-store"};
  if (data !== undefined) {
    options.method = "POST";
    if (data instanceof FormData) options.body = data;
    else {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(data);
    }
  }
  const response = publicSite ? await window.WorkHomeCloud.request(path,options) : await fetch(apiUrl(path),options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || say("unknownError"));
  return result;
}
let timer, driverLimit = 60;
async function refresh() {
  clearTimeout(timer);
  try {
    const next = await api("status");
    if (next.version && next.version !== state.version) {
      focus = selectRequestedDriver(next) || next.roster.find(row=>row.trips.length)?.id || "";
      selected.clear();
      drafts.clear();
      start.value = next.start.slice(0,16);
      direction.value = next.direction || "work_to_home";
      segment = 0;
      driverLimit = 60;
    }
    const {captures:nextCaptures,capture_states:nextCaptureStates,...nextData} = next;
    const {captures:currentCaptures,capture_states:currentCaptureStates,...currentData} = state;
    const changed = JSON.stringify(nextData) !== JSON.stringify(currentData);
    const newWorkbook = Boolean(next.contacts && next.contacts.timestamp !== state.contacts?.timestamp);
    if (newWorkbook) drafts.clear();
    state = next;
    syncMapCaptures();
    if (changed) draw();
    else if (JSON.stringify(nextCaptures) !== JSON.stringify(currentCaptures)) drawStatus();
    if (newWorkbook && get("contactDialog").open) showContacts(1);
  } catch (error) { problem = error.message; draw(); }
  timer = setTimeout(refresh,publicSite ? 2000 : state.busy || state.captures?.pending || state.whatsapp_authorizing ? 1200 : state.shared ? 60000 : 9000);
}
async function run(path,data={}) {
  if (locked()) return;
  clearTimeout(timer);
  problem = feedback = "";
  pending = true;
  draw();
  let result;
  try { result = await api(path,data); }
  catch (error) { problem = error.message; }
  finally { pending = false; await refresh(); draw(); }
  return result;
}
async function plan(ids) {
  const version = state.version;
  const current = new Map(ids.map(id=>[id,state.plans?.[id]?.id]));
  const accepted = await run("plan",{version,drivers:ids,delay_minutes:0});
  if (accepted) {
    pendingPlanReview = {version,previousPlans:current};
    reviewPlannedRuns();
  }
}
const themePreference = matchMedia("(prefers-color-scheme: dark)");
const themeButton = get("theme");
let preferredTheme = localStorage.getItem("work-home-theme");
function renderThemeButton() {
  themeButton.textContent = say(document.documentElement.dataset.theme === "dark" ? "lightTheme" : "darkTheme");
}
function applyTheme() {
  document.documentElement.dataset.theme = ["light","dark"].includes(preferredTheme)
    ? preferredTheme : (themePreference.matches ? "dark" : "light");
  renderThemeButton();
}
themeButton.onclick = ()=>{
  preferredTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("work-home-theme",preferredTheme);
  applyTheme();
};
themePreference.addEventListener("change",applyTheme);
applyTheme();

function updateLanguage() {
  document.documentElement.lang = lang ? "en-SG" : "zh-SG";
  renderThemeButton();
  get("language").textContent = lang ? "中文" : "English";
  for (const item of document.querySelectorAll("[data-key]")) item.textContent = say(item.dataset.key);
  get("search").placeholder = say("search");
  get("search").setAttribute("aria-label",say("search"));
  draw();
}
function renderRoster() {
  const parent = get("drivers");
  const query = get("search").value.trim().toLowerCase();
  const filtered = roster().filter(row => (!get("eligible").checked || row.trips.length) &&
    (row.name.toLowerCase().includes(query) || driverEds(row).toLowerCase().includes(query) || row.trips.some(t=>t.plate.toLowerCase().includes(query))));
  const eligible = roster();
  get("driverCount").textContent = filtered.length + " / " + roster().length;
  const checked = get("selectAll");
  checked.disabled = !routeAllowed() || !eligible.length;
  checked.checked = Boolean(eligible.length && eligible.every(row=>selected.has(row.id)));
  checked.indeterminate = !checked.checked && eligible.some(row=>selected.has(row.id));
  checked.onchange = () => {
    eligible.forEach(row => checked.checked ? selected.add(row.id) : selected.delete(row.id));
    draw();
  };
  const scrollAt = parent.scrollTop;
  for (const item of parent.querySelectorAll(".driver")) revealObserver.unobserve(item);
  parent.replaceChildren();
  if (!filtered.length) element("p",say(state.version ? "none" : "noData"),parent,"notice");
  for (const row of filtered.slice(0,driverLimit)) {
    const line = element("div","",parent,"driver" + (focus === row.id ? " current":""));
    const checkbox = element("input","",line);
    checkbox.type = "checkbox";
    checkbox.setAttribute("aria-label",say("selectDriver") + " " + row.name);
    checkbox.disabled = !routeAllowed();
    checkbox.checked = selected.has(row.id);
    checkbox.onchange = () => { checkbox.checked ? selected.add(row.id) : selected.delete(row.id); draw(); };
    const open = button(line,"",()=>{focus=row.id; segment=0; feedback=""; draw();},false,"driver-open");
    if (focus === row.id) open.setAttribute("aria-current","true");
    element("b",row.name,open);
    element("small","EDS · " + driverEds(row),open);
    const plates = [...new Set(row.trips.map(t=>t.plate).filter(Boolean))].join(" / ");
    if (plates) element("small",plates,open);
    element("span",String(row.trips.length),line,"count");
  }
  if (filtered.length > driverLimit) button(parent,"moreDrivers",()=>{driverLimit+=60;renderRoster();});
  parent.scrollTop = scrollAt;
  watchReveal(parent.querySelectorAll(".driver"));
}
function mapLink(host,link) {
  const a = element("a",say("openMap"),host,"link-button");
  a.href = link.url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
}
function mapKey(route,index) {
  return route.id + ":" + index;
}
function syncMapCaptures() {
  const activeKeys = new Set();
  const drivers = new Map(roster().map(row=>[row.id,row]));
  for (const [driver,route] of Object.entries(state.plans || {})) {
    const row = drivers.get(driver);
    if (!row) continue;
    route.links.forEach((_,index)=>{
      const key = mapKey(route,index);
      activeKeys.add(key);
      const capture = mapCaptures.get(key) || {row,route,index};
      // Older backends support background capture but do not report per-segment readiness.
      capture.stage = state.capture_states?.[route.id]?.[index] ?? "ready";
      mapCaptures.set(key,capture);
    });
  }
  for (const [key,capture] of mapCaptures) {
    if (activeKeys.has(key)) continue;
    if (capture.url) URL.revokeObjectURL(capture.url);
    mapCaptures.delete(key);
  }
  downloadReadyMaps();
  mapView?.();
}
function downloadReadyMaps() {
  for (const [key,capture] of mapCaptures) {
    if (activeMapDownloads >= 3) break;
    if (capture.loading || capture.error || capture.url || capture.stage !== "ready") continue;
    capture.loading = true;
    activeMapDownloads++;
    prepareMapCard(capture).then(blob=>{
      if (mapCaptures.get(key) !== capture) return;
      capture.blob = blob;
      capture.url = URL.createObjectURL(blob);
    }).catch(()=>{
      capture.error = true;
    }).finally(()=>{
      capture.loading = false;
      activeMapDownloads--;
      mapView?.();
      drawStatus();
      downloadReadyMaps();
    });
  }
}
async function prepareMapCard({row,route,index}) {
  const path = "map/" + route.id + "/" + index + "/image";
  const response = publicSite ? await window.WorkHomeCloud.request(path) :
    await fetch(apiUrl(path),{headers:requestHeaders()});
  if (!response.ok) throw new Error(say("captureError"));
  const card = await routeImage(row,route,index,await response.blob());
  if (!card) throw new Error(say("captureError"));
  return card;
}
const routePreview = get("routePreview");
const routePreviewImage = get("routePreviewImage");
routePreview.addEventListener("close",()=>{
  URL.revokeObjectURL(routePreviewImage.src);
  routePreviewImage.removeAttribute("src");
});
function showMap(host,route,copySnapshot) {
  const index = segment;
  const key = mapKey(route,index);
  let lastView;
  mapView = ()=>{
    if (!host.isConnected) return;
    const capture = mapCaptures.get(key);
    const view = capture?.url || (capture?.loading ? "pending" :
      capture?.error || capture?.stage === "failed" ? "failed" : "pending");
    if (view === lastView) return;
    lastView = view;
    copySnapshot.disabled = !capture?.url;
    host.replaceChildren();
    if (capture?.url) {
      const thumbnail = button(host,"",()=>{
        routePreviewImage.alt = say("routePreview");
        routePreviewImage.src = URL.createObjectURL(capture.blob);
        routePreview.showModal();
      },false,"snapshot-trigger");
      thumbnail.setAttribute("aria-label",say("enlargeSnapshot"));
      thumbnail.title = say("enlargeSnapshot");
      const img = element("img","",thumbnail);
      img.alt = say("map");
      img.src = capture.url;
      return;
    }
    const placeholder = element("div","",host,"map-placeholder");
    placeholder.setAttribute("role","status");
    element("h3",say(view === "failed" ? "captureError" : "mapLoading"),placeholder);
    if (view === "failed") {
      const links = element("div","",placeholder,"links");
      button(links,"retry",()=>{
        capture.error = false;
        capture.stage = "ready";
        downloadReadyMaps();
        mapView?.();
      });
      mapLink(links,route.links[index]);
    }
  };
  mapView();
}
async function routeImage(row,route,index,mapBlob) {
  const link = route.links[index];
  const map = mapBlob ? await createImageBitmap(await mapBlob) : null;
  const canvas = document.createElement("canvas");
  const width = map ? 720 : 400;
  const scale = 2.5;
  const panelWidth = map ? 218 : width;
  const mapWidth = width - panelWidth;
  const margin = 13;
  const pen = canvas.getContext("2d");
  const font = "12px system-ui";
  const mapHeight = map ? Math.round(map.height * mapWidth / map.width) : 0;
  pen.font = font;
  const stops = link.stops.map(stop=>{
    const lines = [];
    let line = "";
    for (const word of stop.split(/\s+/)) {
      if (line && pen.measureText(line + " " + word).width > panelWidth - 49) {
        lines.push(line);
        line = "";
      }
      line += (line ? " " : "") + word;
    }
    return [...lines,line];
  });
  const stopHeight = stops.reduce((height,lines)=>height + Math.max(34,lines.length * 15 + 14),0);
  const metrics = Number.isFinite(link.seconds) && Number.isFinite(link.meters);
  const bottom = metrics ? 32 : 12;
  const height = Math.max(mapHeight, 79 + stopHeight + bottom);
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  pen.scale(scale,scale);
  pen.imageSmoothingQuality = "high";
  pen.fillStyle = "#f4f8f6";
  pen.fillRect(0,0,width,height);
  if (map) {
    // Keep the complete map, including the copyright and scale at its edges.
    pen.drawImage(map,panelWidth,(height - mapHeight) / 2,mapWidth,mapHeight);
    map.close();
  }
  pen.fillStyle = "#fff";
  pen.fillRect(0,0,panelWidth,height);
  pen.fillStyle = "#e0e9e5";
  if (map) pen.fillRect(panelWidth-1,0,1,height);
  pen.fillStyle = "#173e35";
  pen.font = "bold 15px system-ui";
  pen.fillText(row.name,margin,23,panelWidth - 2 * margin);
  pen.font = font;
  const plates = [...new Set(row.trips.map(trip=>trip.plate).filter(Boolean))].join(" / ");
  const caption = link.at.slice(0,16).replace("T"," ") + " SGT · " + (index + 1) + "/" + route.links.length;
  pen.fillText(caption,margin,42,panelWidth - 2 * margin);
  if (plates) pen.fillText(plates,margin,60,panelWidth - 2 * margin);
  let y = 72;
  stops.forEach((lines,i)=>{
    const continuing = index > 0 && route.links[index - 1].at === link.at;
    const stopBox = Math.max(29,lines.length * 15 + 9);
    pen.strokeStyle = "#d6e4df";
    pen.beginPath();
    pen.roundRect(30,y,panelWidth - 30 - margin,stopBox,5);
    pen.stroke();
    pen.fillStyle = i === stops.length - 1 ? "#aa362e" : "#173e35";
    pen.fillText(i ? String(i) : continuing ? "↪" : "↑",margin,y + 18);
    pen.fillStyle = "#173e35";
    lines.forEach((line,j)=>pen.fillText(line,38,y + 17 + j * 15,panelWidth - 48));
    y += stopBox + 5;
  });
  if (metrics) {
    pen.font = "bold 13px system-ui";
    pen.fillStyle = "#177355";
    pen.fillText(Math.ceil(link.seconds / 60) + " min · " + (link.meters / 1000).toFixed(1) + " km",margin,y + 15);
  }
  return new Promise(resolve=>canvas.toBlob(resolve,"image/png"));
}
async function copyImage(row,route,index,stopCard=false) {
  const image = stopCard ? routeImage(row,route,index) : mapCaptures.get(mapKey(route,index))?.blob;
  if (!image) return;
  try {
    await navigator.clipboard.write([new ClipboardItem({"image/png":Promise.resolve(image)})]);
    feedback = "imageCopied";
  } catch {
    try {
      const blob = await image;
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "lylo-work-to-home-" + (index + 1) + ".png";
      link.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
      feedback = "imageSaved";
    } catch { feedback = "imageError"; }
  }
  drawStatus();
}
function renderRoute() {
  const row = roster().find(item=>item.id===focus);
  const route = state.plans?.[focus];
  const actions = get("routeActions"), body = get("routeBody");
  actions.replaceChildren();
  body.replaceChildren();
  mapView = null;
  get("routeTitle").textContent = row?.name || say("noDriver");
  get("subtitle").textContent = row ? row.trips.length + " " + say("trips") : "";
  const contact = get("routePhone");
  contact.hidden = !row;
  contact.replaceChildren();
  if (row) {
    element("span","EDS · " + driverEds(row) + "  |  " + say("driverPhone") + " · ",contact);
    const number = row.phone_source === "conflict" ? say("conflicts") : row.phone || say("noDriverPhone");
    element(row.phone ? "strong" : "span",number,contact);
  }
  if (state.historical && row?.trips.length && !route) {
    button(actions,"plan",()=>plan([row.id]),!routeAllowed());
    if (state.errors?.[focus]) element("p",say("routeError"),body,"warning");
    const content = element("div","",body,"route-content");
    element("h3",say("history"),content);
    const trips = element("ul","",content,"timeline");
    for (const trip of [...row.trips].sort((a,b)=>a.at.localeCompare(b.at))) {
      const line = element("li","",trips);
      element("span","↑",line,"stop-index");
      element("span",trip.at.slice(11,16)+" SGT · "+trip.pickup+" → "+trip.dropoff+
        " · "+say(trip.completed ? "tripCompleted" : "tripRecorded"),line);
    }
    return;
  }
  if (!row || !route) {
    const view = element("div","",body,"empty");
    element("h3",say(!row ? "noDriver" : row.trips.length ? "noPlan" : "noTrips"),view);
    if (state.errors?.[focus]) element("p",say("routeError"),view,"warning");
    if (row?.trips.length) button(actions,"plan",()=>plan([row.id]),!routeAllowed());
    return;
  }
  segment = Math.min(segment,route.links.length - 1);
  const link = route.links[segment];
  button(actions,"copy",async ()=>{
    const links = route.links.map(item=>item.url).join("\n");
    try {
      await navigator.clipboard.writeText(links);
      feedback = "copied";
    } catch {
      get("copyText").value = links;
      get("copyDialog").showModal();
      get("copyText").select();
    }
    drawStatus();
  });
  const copySnapshot = button(actions,"copyImage",()=>copyImage(row,route,segment),true);
  button(actions,"copyCard",()=>copyImage(row,route,segment,true));
  mapLink(actions,link);
  button(actions,"plan",()=>plan([row.id]),!routeAllowed());
  const content = element("div","",body,"route-content");
  const timing = link.seconds !== undefined ? " · " + Math.ceil(link.seconds / 60) + " min · " + (link.meters / 1000).toFixed(1) + " km" : "";
  element("p",say(route.method) + timing,content,"notice");
  if (route.schedule_conflicts?.length) {
    const alert = element("section","",content,"dropoff-alert");
    element("h3",say("scheduleConflict"),alert);
    renderScheduleEvents(alert,route.schedule_conflicts);
    if (route.method === "schedule") element("p",say("scheduleOnly"),alert);
  }
  if (state.historical) element("p",say("historicalRoute"),content,"notice");
  else if (!state.road_ready) element("p",say("routeSetup"),content,"notice");
  const tabs = element("div","",content,"segment-tabs");
  route.links.forEach((item,index)=>{
    const tab=button(tabs,"",()=>{segment=index;renderRoute();});
    tab.textContent = (lang ? say("segment")+" "+(index+1) : "第 "+(index+1)+" 段")+" · "+item.at.slice(11,16);
    tab.setAttribute("aria-pressed",String(index===segment));
  });
  showMap(element("figure","",content,"map"),route,copySnapshot);
  const stops = element("ol","",content,"timeline");
  link.stops.forEach((stop,index)=>{
    const li = element("li","",stops);
    const continuation = segment > 0 && route.links[segment - 1].at === link.at;
    const label = index ? String(index) : continuation ? "↪" : "↑";
    const marker = element("span",label,li,"stop-index");
    marker.title = say(index ? "drop" : "pickup");
    element("span",stop,li);
  });
  const exp = Date.parse(state.start) + 3600000 <= Date.now();
  if (exp) element("p",say("expired"),content,"warning");
  for (const warning of route.warnings) element("p",say(warning === "pickup_conflict" ? "conflict":"unverified"),content,"warning");
  if (row.ambiguous && row.phone_source !== "excel") element("p",say("identity"),content,"warning");
  const sender = element("form","",content,"send-line");
  const recipient = element("label",say("recipient"),sender,"recipient");
  const phone = element("input","",recipient);
  phone.type = "tel";
  phone.autocomplete = "off";
  phone.required = true;
  phone.disabled = locked();
  phone.maxLength = 40;
  phone.placeholder = "+65 …";
  const verified = row.phone_source === "excel" ? row.phone : "";
  const candidates = row.phone_candidates || [];
  const defaultTemplate = messageTemplates.find(item=>item.id === "sls-manual") || messageTemplates[0];
  const draftKey = route.id + ":" + segment;
  const draft = drafts.get(draftKey) || {
    message:fillTripTemplate(defaultTemplate,row,link), templateId:defaultTemplate.id, templateName:defaultTemplate.name
  };
  drafts.set(draftKey,draft);
  phone.value = draft.phone ?? verified;
  element("small",say(exp ? "historicalPhoneHelp" : "saveRecipientHelp"),recipient);
  if (candidates.length) element("small",say("candidates") + " · " + candidates.join(" / "),recipient,"warning");
  const templates = element("fieldset","",sender,"message-templates");
  element("legend",say("templates"),templates);
  element("small",say("templateHelp"),templates);
  const templateControls = element("div","",templates,"links");
  const templateSelect = element("select","",templateControls);
  templateSelect.setAttribute("aria-label",say("chooseTemplate"));
  const emptyTemplate = element("option",say("chooseTemplate"),templateSelect);
  emptyTemplate.value = "";
  for (const item of messageTemplates) {
    const option = element("option",item.name,templateSelect);
    option.value = item.id;
  }
  const nameLabel = element("label",say("templateName"),templates,"draft-text");
  const templateName = element("input","",nameLabel);
  templateName.maxLength = 100;
  templateSelect.value = draft.templateId || defaultTemplate.id;
  templateName.value = draft.templateName ?? messageTemplates.find(item=>item.id === templateSelect.value)?.name ?? "";
  templateName.oninput = ()=>{
    draft.templateName = templateName.value;
    drafts.set(draftKey,{...draft});
  };
  const formatDetails = element("details","",templates);
  element("summary",say("templateFormat"),formatDetails);
  const formatLabel = element("label",say("templateFields"),formatDetails,"draft-text");
  const templateFormat = element("textarea","",formatLabel);
  templateFormat.rows = 6;
  templateFormat.disabled = locked();
  function updateTemplateFormat() {
    const current = messageTemplates.find(item=>item.id === templateSelect.value);
    formatDetails.hidden = current?.id !== "sls-manual";
    templateFormat.value = formatDetails.hidden ? "" : current.message;
  }
  updateTemplateFormat();
  templateSelect.onchange = ()=>{
    const chosen = messageTemplates.find(item=>item.id === templateSelect.value);
    if (!chosen) return;
    draft.templateId = chosen.id;
    draft.templateName = chosen.name;
    templateName.value = chosen.name;
    updateTemplateFormat();
    message.value = fillTripTemplate(chosen,row,link);
    edited();
  };
  button(templateControls,"applyTemplate",()=>{
    const chosen = messageTemplates.find(item=>item.id === templateSelect.value);
    if (!chosen) return;
    message.value = fillTripTemplate(chosen,row,link);
    edited();
  },locked());
  function saveMessageTemplate(asNew) {
    const name = templateName.value.trim();
    if (!name) { templateName.focus(); return; }
    const current = messageTemplates.find(item=>item.id === templateSelect.value);
    if (!asNew && !current) { templateSelect.focus(); return; }
    const id = asNew ? crypto.randomUUID() : current.id;
    const content = current?.id === "sls-manual" && !asNew ? templateFormat.value : message.value;
    if (!content.trim()) { (asNew || formatDetails.hidden ? message : templateFormat).focus(); return; }
    const item = {id,name,message:content};
    const next = asNew ? [...messageTemplates,item] : messageTemplates.map(value=>value.id === id ? item : value);
    try {
      localStorage.setItem(templateStorageKey,JSON.stringify(next));
      messageTemplates = next;
      if (asNew) {
        const option = element("option",name,templateSelect);
        option.value = id;
      } else templateSelect.selectedOptions[0].textContent = name;
      templateSelect.value = id;
      draft.templateId = id;
      draft.templateName = name;
      if (item.id === "sls-manual") {
        message.value = fillTripTemplate(item,row,link);
        edited();
      }
      updateTemplateFormat();
      drafts.set(draftKey,{...draft});
      feedbackLine.textContent = say("templateSaved");
    } catch { feedbackLine.textContent = say("templateFailed"); }
  }
  button(templateControls,"saveTemplate",()=>saveMessageTemplate(false),locked());
  button(templateControls,"newTemplate",()=>saveMessageTemplate(true),locked());
  const messageLabel = element("label",say("draftText"),sender,"draft-text");
  const message = element("textarea","",messageLabel);
  message.value = draft.message;
  message.rows = 10;
  message.required = true;
  message.disabled = locked();
  const localDraftLink = element("a",say("localPassengerDraft"),messageLabel);
  localDraftLink.href = localOrigin + "/#" + new URLSearchParams({draftWindow:state.start.slice(0,16),driver:row.id,direction:direction.value});
  localDraftLink.target = "_blank";
  localDraftLink.rel = "noopener";
  const updatePassengerDraftLink = ()=> {
    localDraftLink.hidden = !publicSite || !/\[Passenger (name|phone)\]/.test(message.value);
  };
  updatePassengerDraftLink();
  if (row.phone_source === "conflict") element("small",say("conflicts"),sender,"warning");
  else if (!verified && !draft.phone) element("small",say("enterRecipient"),sender,"warning");
  const blocked = !routeAllowed() ||
    ["sent","unknown"].includes(route.send_state) || route.warnings.includes("pickup_conflict");
  const savePhone = button(sender,"savePhone",async()=>{
    if (!phone.reportValidity()) return;
    const result = await run("recipient",{driver:row.id,plan:route.id,phone:phone.value});
    if (result) {
      drafts.set(draftKey,{...draft,phone:result.phone,message:message.value,phoneSaved:true,confirmation:"",whatsappUrl:""});
      renderRoute();
    }
  },locked() || !validWindow() || !phone.value.trim() || phone.value === verified);
  const confirmDraft = element("button",say("confirm"),sender);
  confirmDraft.type = "submit";
  confirmDraft.disabled = blocked;
  const send = button(sender,"send",async()=>{
    if (blocked || locked() || state.whatsapp_authorizing) return;
    if (!draft.confirmation) {
      feedbackLine.textContent = say("confirmBeforeSend");
      feedbackLine.scrollIntoView({block:"nearest"});
      confirmDraft.focus();
      return;
    }
    const tab = window.open("about:blank","lylo-whatsapp-web");
    const token = draft.confirmation;
    draft.confirmation = "";
    const result = await run("send",{driver:row.id,plan:route.id,confirmation:token});
    if (result?.whatsapp_url?.startsWith("https://web.whatsapp.com/send?")) {
      if (tab) { tab.location.href = result.whatsapp_url; tab.focus(); }
      else window.location.assign(result.whatsapp_url);
      drafts.set(draftKey,{...draft,confirmation:"",whatsappUrl:result.whatsapp_url});
      renderRoute();
    } else if (tab && tab.location.href === "about:blank") tab.close();
  },blocked || state.whatsapp_authorizing,"primary");
  if (draft.whatsappUrl?.startsWith("https://web.whatsapp.com/send?") && !blocked) {
    const open = element("a",say("openOwnWhatsApp"),sender,"link-button");
    open.href = draft.whatsappUrl;
    open.target = "lylo-whatsapp-web";
    open.rel = "noopener";
  }
  const feedbackLine = element("small",draft.confirmation ? say(draft.saved_phone ? "recipientSaved" : "confirmed")
    : draft.phoneSaved ? say("phoneSaved") : "",sender);
  feedbackLine.setAttribute("role","status");
  function edited() {
    updatePassengerDraftLink();
    draft.message = message.value;
    draft.phone = phone.value;
    draft.confirmation = "";
    draft.whatsappUrl = "";
    drafts.set(draftKey,{...draft});
    sender.querySelector("a.link-button")?.remove();
    feedbackLine.textContent = say("confirmBeforeSend");
  }
  message.oninput = edited;
  phone.oninput = ()=>{
    edited();
    savePhone.disabled = locked() || !validWindow() || !phone.value.trim() || phone.value === verified;
  };
  sender.onsubmit = async event => {
    event.preventDefault();
    if (blocked) return;
    if (draft.templateId === "sls-manual" && [...message.value.matchAll(tripFields)].length) {
      feedbackLine.textContent = say("checkTemplateFields");
      message.focus();
      return;
    }
    const reviewed = await run("confirm",{driver:row.id,plan:route.id,phone:phone.value,message:message.value});
    if (reviewed) { drafts.set(draftKey,{...draft,...reviewed}); renderRoute(); }
  };
  if (route.send_state) {
    const needsWhatsAppLogin = route.send_state === "failed" &&
      (state.problem?.includes("WhatsApp session needs authorization") ||
       state.problem?.includes("关闭占用专用配置的窗口"));
    element("p",route.send_state === "opening" ? say("linkingWhatsApp") : needsWhatsAppLogin ? errText(state.problem) : say(route.send_state),content,
      needsWhatsAppLogin ? "warning" : "notice");
  }
}
function drawError() {
  const value = problem || state.whatsapp_problem || state.problem || "";
  get("error").textContent = errText(value);
  get("error").hidden = !value;
}
function drawStatus() {
  pagesControls();
  document.querySelector(".brand b").textContent = direction.value === "home_to_work" ? "Home to Work" : "Work to Home";
  get("connection").textContent = say(state.access_ready ? "connected" : "disconnected");
  const active = roster().filter(row=>row.trips.length);
  const loaded = state.version ? active.length+" "+say("matched")+" · "+active.reduce((n,r)=>n+r.trips.length,0)+" "+say("trips")
    +(state.excluded ? " · "+state.excluded+" "+say("excluded"):"")
    +(state.historical ? " · "+say("history"):"") : say("noData");
  const status = locked() ? say(({load:"reading",plan:"planning",pool:"poolWorking",send:"sending",compare_dropoff:"comparingDropoff"})[state.operation] || "working")
    : feedback ? say(feedback) : state.version && !validWindow() ? say("changed") : loaded;
  const images = state.captures;
  const preparedImages = [...mapCaptures.values()].filter(capture=>capture.url).length;
  get("status").textContent = status + (images?.total && !feedback
    ? " · " + say("capturesReady") + " " + preparedImages + "/" + images.total +
      (images.failed ? " · " + say("capturesFailed") + " " + images.failed : "") : "");
  get("load").disabled = start.disabled = direction.disabled = locked();
  const authMessage = state.whatsapp_authorizing ? "linkingWhatsApp" :
    ({opened:"opened",cancelled:"cancelled",failed:"whatsappFailed"})[state.whatsapp_auth];
  if (authMessage) get("status").append(" · " + say(authMessage));
  get("uploadContacts").disabled = get("importLink").disabled = locked();
  const contacts = get("contactSummary");
  contacts.replaceChildren();
  if (state.contacts) {
    const {filename,rows,matched,conflicts} = state.contacts;
    element("span",filename + " · " + say("imported") + " " + rows +
      " · " + say("matchedNumbers") + " " + matched + (conflicts ? " · " + say("conflicts") + " " + conflicts : ""),contacts);
    button(contacts,"contactDetails",()=>showContacts(1));
  }
  get("planAll").disabled = !routeAllowed() || !active.length;
  get("addDropoff").disabled = !routeAllowed() || !active.length;
  get("planSelected").disabled = !routeAllowed() || !active.some(row=>selected.has(row.id));
  get("planSelected").textContent = say("planSelected") + (selected.size ? " · " + selected.size : "");
  drawError();
}
const poolDialog = element("dialog","",document.body,"modal");
let pendingPoolReview = null, waitingForPool = false;
function showPoolRecommendation(options = state.pool_recommendations || []) {
  if (!options.length || !routeAllowed() || document.querySelector("dialog[open]")) return;
  poolDialog.replaceChildren();
  element("h2",say("poolTitle"),poolDialog);
  const selector = element("select","",poolDialog);
  selector.setAttribute("aria-label",say("poolTitle"));
  const name = id=>roster().find(row=>row.id === id)?.name || id;
  for (const item of options) {
    const option = element("option",item.at.slice(11,16) + " · " + item.dropoff + " · " + name(item.source) + " (" + item.source_plate + ") → " + name(item.target) + " (" + item.target_plate + ")",selector);
    option.value = item.id;
  }
  const detail = element("p","",poolDialog);
  const capacity = element("label",say("poolSeats"),poolDialog);
  const seats = element("input","",capacity);
  seats.type = "number";
  seats.step = "1";
  seats.max = "99";
  element("p",say("poolScope"),poolDialog,"notice");
  const controls = element("div","",poolDialog,"links");
  button(controls,"close",()=>poolDialog.close());
  const confirm = button(controls,"poolConfirm",async()=>{
    if (!seats.reportValidity() || !routeAllowed()) return;
    const recommendation = selector.value;
    poolDialog.close();
    waitingForPool = true;
    if (!await run("pool",{version:state.version,recommendation,seats:Number(seats.value)})) waitingForPool = false;
  },true,"primary");
  function showChoice() {
    const item = options.find(item=>item.id === selector.value);
    const total = item.source_pax + item.target_pax;
    detail.textContent = say("poolVehicles") + " · " + item.pickup + " · " +
      item.source_pax + " + " + item.target_pax + " = " + total + " Pax";
    seats.min = String(total);
    seats.value = "";
    confirm.disabled = true;
  }
  selector.onchange = showChoice;
  seats.oninput = ()=>{ confirm.disabled = !seats.value || !seats.validity.valid; };
  showChoice();
  poolDialog.showModal();
}

function draw() {
  if (waitingForPool && !locked()) {
    waitingForPool = false;
    if (!problem && !state.problem) feedback = "poolDone";
  }
  drawStatus();
  renderRoster();
  renderRoute();
  get("poolReview")?.remove();
  if (state.pool_recommendations?.length && routeAllowed()) {
    const review = button(get("planAll").parentElement,"poolReview",()=>showPoolRecommendation());
    review.id = "poolReview";
  }
  if (get("dropoffDialog").open) renderDropoff();
  reviewPlannedRuns();
  if (get("scheduleDialog").open) renderScheduleReview();
  reviewPoolingAfterPlan();
}
function reviewPoolingAfterPlan() {
  if (!pendingPoolReview) return;
  const {version,drivers} = pendingPoolReview;
  if (version !== state.version || !validWindow()) {
    pendingPoolReview = null;
    return;
  }
  if (!routeAllowed() || document.querySelector("dialog[open]")) return;
  pendingPoolReview = null;
  const options = (state.pool_recommendations || []).filter(item=>
    drivers.has(item.source) || drivers.has(item.target));
  showPoolRecommendation(options);
}
function renderScheduleEvents(target, events, insertion=false) {
  const list = element("ul","",target);
  const time = iso=>iso.slice(5,16).replace("T"," ")+" SGT";
  for (const event of events) {
    const cause = event.stage === "previous" ? "previousRun" : insertion ? "laterRun" : "scheduledRunRisk";
    element("li",(event.name ? event.name+" · " : "")+say(cause)+
      " · "+say("scheduledPickup")+" "+time(event.scheduled)+
      " · "+say("estimatedAvailable")+" "+time(event.projected)+
      " (+"+Math.ceil(event.late/60)+" min)",list);
  }
}
function renderScheduleReview() {
  const target = get("scheduleResults");
  target.replaceChildren();
  element("p",say("scheduleNotice"),target);
  renderScheduleEvents(target,scheduleReview);
  if (scheduleReview.some(item=>item.scheduleOnly)) element("p",say("scheduleOnly"),target);
}
function reviewPlannedRuns() {
  if (!pendingPlanReview || locked()) return;
  const {version,previousPlans} = pendingPlanReview;
  pendingPlanReview = null;
  if (version !== state.version || !validWindow()) return;
  const plannedDrivers = new Set();
  scheduleReview = [];
  for (const [id,prevId] of previousPlans) {
    const route = state.plans?.[id];
    if (!route || route.id === prevId) continue;
    plannedDrivers.add(id);
    const name = roster().find(row=>row.id===id)?.name;
    for (const event of route.schedule_conflicts || []) {
      scheduleReview.push({...event,name,scheduleOnly:route.method === "schedule"});
    }
  }
  if (plannedDrivers.size) pendingPoolReview = {version,drivers:plannedDrivers};
  if (scheduleReview.length) {
    renderScheduleReview();
    if (!get("scheduleDialog").open) get("scheduleDialog").showModal();
  }
  reviewPoolingAfterPlan();
}
get("closeSchedule").onclick = ()=>get("scheduleDialog").close();
get("scheduleDialog").addEventListener("close",reviewPoolingAfterPlan);
let comparingDropoff = false;
function renderDropoff() {
  const target = get("dropoffResults");
  target.replaceChildren();
  get("dropoffScope").textContent = say(state.historical ? (selected.size ? "historicalSelected" : "historicalAll")
    : (selected.size ? "selectedScope" : "allScope"));
  get("compareDropoff").disabled = locked() || !validWindow();
  get("dropoffPostal").disabled = get("dropoffDeparture").disabled = get("dropoffDelay").disabled = locked();
  if (!comparingDropoff) return;
  if (locked() && !state.dropoff) {
    element("p",say("comparingDropoff"),target,"notice");
    return;
  }
  const result = state.dropoff;
  if (problem || state.problem) {
    element("p",errText(problem || state.problem),target,"notice error");
    return;
  }
  if (!result) return;
  element("p",say(result.source === "maps" ? "estimatesFromMaps" : "estimatesFromRoutes"),target,"notice");
  if (result.unverified) element("p",say("unverifiedDropoff"),target,"warning");
  if (result.conflicts?.length) {
    const alert = element("section","",target,"dropoff-alert");
    alert.setAttribute("role","alert");
    element("h3",say("scheduleConflict"),alert);
    renderScheduleEvents(alert,result.conflicts,true);
    if (result.choices.length) element("p",say("safeAlternatives"),alert);
    else element("p",say("noSafeDropoff"),alert);
    if (result.can_expand) button(alert,"rerouteAll",()=>compareDropoff([]),locked() || !validWindow());
  }
  for (const [index,row] of result.choices.entries()) {
    const card = element("article","",target,"dropoff-choice");
    element("h3",(index ? "" : say("recommended")+" · ")+row.name,card);
    element("p",row.at.slice(0,16).replace("T"," ")+" SGT · "+row.pickup,card,"notice");
    const mins = Math.round(row.extra / 60);
    element("p",say("addedTime")+": "+(mins > 0 ? "+" : "")+mins+" min"+
      (row.next_pickup ? " · "+say("nextPickup")+" "+row.next_pickup.slice(11,16)+" SGT" : "")+
      (row.projected_next ? " · "+say("estimatedAvailable")+" "+row.projected_next.slice(11,16)+" SGT" : ""),card);
    const stops = element("ol","",card);
    for (const stop of row.drops) element("li",stop,stops);
    button(card,"applyDropoff",async()=>{
      const applied=await run("dropoff/apply",{version:state.version,comparison:result.id,driver:row.driver});
      if (applied) {
        focus=applied.driver;
        segment=0;
        feedback="insertion";
        get("dropoffDialog").close();
        draw();
      }
    },locked() || !validWindow(),index ? "" : "primary");
  }
  element("p",say("localDropoff"),target,"notice");
}
get("addDropoff").onclick = ()=>{
  comparingDropoff=false;
  renderDropoff();
  get("dropoffDialog").showModal();
};
get("closeDropoff").onclick = ()=>get("dropoffDialog").close();
async function compareDropoff(drivers) {
  const postal=get("dropoffPostal").value.trim();
  const departure=get("dropoffDeparture").value;
  const delay_minutes=Number(get("dropoffDelay").value);
  comparingDropoff=true;
  await run("dropoff/compare",{version:state.version,postal,drivers,delay_minutes,
    ...(departure ? {departure:departure+":00+08:00"} : {})});
}
get("dropoffForm").onsubmit = event=>{
  event.preventDefault();
  compareDropoff([...selected]);
};
for (const input of ["dropoffPostal","dropoffDeparture","dropoffDelay"]) {
  get(input).oninput=()=>{
    comparingDropoff=false;
    renderDropoff();
  };
}
let contactSearchTimer, contactRequest = 0;
async function showContacts(page) {
  const request = ++contactRequest;
  try {
    const q = get("contactSearch").value.trim();
    const data = await api("contacts?" + new URLSearchParams({page,q}));
    if (contactRequest !== request) return;
    page = data.page;
    const host = get("contactRows");
    host.replaceChildren();
    if (!data.rows.length) element("p",say("noContacts"),host);
    for (const row of data.rows) {
      const details = element("details","",host);
      const label = row.fields.find(field=>/^(driver name|driver|name|司机姓名|姓名)$/i.test(field.column) && field.value);
      element("summary",(label?.value ? label.value + " · " : "") + row.sheet + " #" + row.line,details);
      button(details,"edit",()=>openContactEditor(row,page));
      const fields = element("dl","",details);
      for (const item of row.fields) {
        element("dt",item.column,fields);
        element("dd",String(item.value ?? "—"),fields);
      }
    }
    const pages = Math.max(1,Math.ceil(data.total / 20));
    get("contactPage").textContent = page + " / " + pages;
    get("previousContacts").disabled = page === 1;
    get("nextContacts").disabled = page === pages;
    get("previousContacts").onclick = ()=>showContacts(page - 1);
    get("nextContacts").onclick = ()=>showContacts(page + 1);
    if (!get("contactDialog").open) get("contactDialog").showModal();
  } catch (error) { problem = error.message; drawError(); }
}
let editRow, editPage;
function openContactEditor(row,page) {
  editRow = row; editPage = page;
  get("editPhone").setCustomValidity("");
  const field = pattern=>row?.fields.find(item=>pattern.test(item.column))?.value || "";
  get("editId").value = field(/^(driver.*id|driver code|driver username|username|eds no\.?|司机编号)$/i);
  get("editName").value = field(/^(driver name|driver|name|full name|司机姓名|姓名)$/i);
  get("editPhone").value = field(/^number$/i);
  get("editDialog").showModal();
}
function showImportedContacts() {
  drafts.clear();
  draw();
  clearTimeout(contactSearchTimer);
  get("contactSearch").value = "";
  return showContacts(1);
}
get("openContacts").onclick = ()=>showContacts(1);
get("uploadContacts").onclick = ()=>get("contactFile").click();
get("contactFile").onchange = async event=>{
  const file = event.target.files[0];
  event.target.value = "";
  if (!file || locked()) return;
  const form = new FormData();
  form.append("file",file);
  if (await run("contacts",form)) await showImportedContacts();
};
get("contactSearch").oninput = ()=>{
  contactRequest++;
  clearTimeout(contactSearchTimer);
  contactSearchTimer=setTimeout(()=>showContacts(1),175);
};
get("addContact").onclick = ()=>openContactEditor(null,1);
get("closeEdit").onclick = ()=>get("editDialog").close();
get("editForm").onsubmit = async event=>{
  event.preventDefault();
  const saved = await run("contacts/edit",{upload:editRow?.upload,sheet:editRow?.sheet,line:editRow?.line,
    driver_id:get("editId").value,name:get("editName").value,phone:get("editPhone").value});
  if (saved) { get("editDialog").close(); drafts.clear(); showContacts(editPage); }
  else if (problem) {get("editPhone").setCustomValidity(errText(problem));get("editPhone").reportValidity();}
};
get("editPhone").oninput = ()=>get("editPhone").setCustomValidity("");
get("importLink").onclick = ()=>get("linkDialog").showModal();
get("closeLink").onclick = ()=>get("linkDialog").close();
get("linkForm").onsubmit = async event=>{
  event.preventDefault();
  const saved = await run("contacts/link",{url:get("workbookUrl").value});
  if (saved) {get("linkDialog").close(); await showImportedContacts(); }
  else if (problem) {get("workbookUrl").setCustomValidity(errText(problem));get("workbookUrl").reportValidity();}
};
get("workbookUrl").oninput = ()=>get("workbookUrl").setCustomValidity("");
get("mapSetup").onclick = ()=>get("mapSetupDialog").showModal();
get("closeMapSetup").onclick = ()=>get("mapSetupDialog").close();
get("mapSetupForm").onsubmit = async event=>{
  event.preventDefault();
  const key = get("routesKey");
  const saved = await run("map/setup",{routes:key.value});
  if (saved) { key.value=""; get("mapSetupDialog").close(); }
  else if (problem) { key.setCustomValidity(errText(problem)); key.reportValidity(); }
};
get("routesKey").oninput = ()=>get("routesKey").setCustomValidity("");
get("filters").onsubmit = e=>{e.preventDefault();run("load",{start:start.value+":00+08:00",direction:direction.value});};
get("planAll").onclick = ()=>plan(roster().filter(row=>row.trips.length).map(row=>row.id));
get("planSelected").onclick = ()=>plan(roster().filter(row=>selected.has(row.id) && row.trips.length).map(row=>row.id));
get("search").oninput = get("eligible").onchange = ()=>{driverLimit=60;renderRoster();};
get("language").onclick = ()=>{lang=1-lang;localStorage.setItem("work-home-lang",lang ? "en":"zh");updateLanguage();};
start.oninput = draw;
direction.onchange = ()=>{ drafts.clear(); draw(); };
const revealObserver = new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      entry.target.classList.add("appeared");
      revealObserver.unobserve(entry.target);
    }
  }
},{threshold:0.08});
function watchReveal(elements) {
  for (const item of elements) revealObserver.observe(item);
}
watchReveal(document.querySelectorAll(".reveal"));
updateLanguage();
refresh().then(()=>{
  if (!publicSite && requestedWindow && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(requestedWindow)) {
    start.value = requestedWindow;
    if (["home_to_work","work_to_home"].includes(requestedDirection)) direction.value = requestedDirection;
    draw();
    if (state.version && !validWindow()) return;
  }
  if (!state.version && !state.busy && !problem) run("load",{start:start.value+":00+08:00",direction:direction.value});
});
