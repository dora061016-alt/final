'use client'

import Image from 'next/image'
import PlaceJournal from './PlaceJournal'
import { useEffect, useRef, useState } from 'react'
import type { ComponentPropsWithoutRef, CSSProperties, FormEvent, PointerEvent as ReactPointerEvent, ReactNode } from 'react'

const categories = [
  ['餐廳', '#E4572E', '#973717', 'food'], ['咖啡廳', '#8B5E3C', '#744427', 'coffee'],
  ['拍照景點', '#2E86AB', '#146484', 'camera'], ['戶外自然', '#3A9D5D', '#21693e', 'leaf'],
  ['逛街購物', '#6A4C93', '#60428c', 'bag'], ['其他', '#8E8E93', '#53545c', 'pin'],
]
const icons: Record<string, ReactNode> = {
  home: <path d="M4 10.5 10.7 4a1.9 1.9 0 0 1 2.6 0l6.7 6.5V19a2 2 0 0 1-2 2h-3.3v-5.5a1 1 0 0 0-1-1h-3.4a1 1 0 0 0-1 1V21H6a2 2 0 0 1-2-2Z"/>,
  sun: <><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></>,
  moon: <path d="M20 15a8.5 8.5 0 0 1-11-11 8.5 8.5 0 1 0 11 11Z"/>,
  help: <><circle cx="12" cy="12" r="9"/><path d="M9.2 9a2.8 2.8 0 1 1 4.3 2.4c-1.3.8-1.5 1.3-1.5 2.1m0 3.2h.01"/></>,
  pin: <><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></>,
  map: <><path d="m4.4 5.8 4.5-2 6.2 2.4 4.5-2a1 1 0 0 1 1.4.9v12.6a1 1 0 0 1-.6.9l-5.3 2.3-6.2-2.4-4.5 2A1 1 0 0 1 3 19.6V6.7a1 1 0 0 1 .6-.9Z"/><path d="M8.9 4v14.5m6.2-12.2v14.6"/></>,
  save: <path d="M6 4h12v17l-6-4-6 4V4Z"/>, route: <><circle cx="6" cy="18" r="3"/><circle cx="18" cy="6" r="3"/><path d="M9 18h6a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6"/></>,
  inbox: <><path d="M3 13.5 6.4 6a2 2 0 0 1 1.8-1.2h7.6A2 2 0 0 1 17.6 6l3.4 7.5v4.2a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.7Z"/><path d="M3.5 13.5h4.8l1.6 2.6h4.2l1.6-2.6h4.8"/></>,
  plus: <path d="M12 5v14M5 12h14"/>, search: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></>,
  food: <><path d="M5 3v6a3 3 0 0 0 6 0V3M8 3v18M19 3c-3 3-4 6-4 10h4m0-10v18"/></>,
  coffee: <><path d="M4 8h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V8Zm13 1h2a2 2 0 0 1 0 4h-2M3 21h16M8 3v2m5-2v2"/></>,
  camera: <><path d="M4 7h4l2-3h4l2 3h4a1 1 0 0 1 1 1v11H3V8a1 1 0 0 1 1-1Z"/><circle cx="12" cy="13" r="3"/></>,
  leaf: <path d="M20 4c-9 0-15 3-15 10a5 5 0 0 0 5 5c7 0 10-6 10-15ZM4 21l10-10"/>,
  bag: <><path d="M5 8h14l2 13H3L5 8Zm4 1V6a3 3 0 0 1 6 0v3"/></>,
  locate: <><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></>,
  right: <path d="m9 6 6 6-6 6"/>, back: <path d="m15 6-6 6 6 6"/>,
  clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
  grid: <><rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/></>,
  close: <path d="m6 6 12 12M18 6 6 18"/>, check: <path d="m5 12 4 4L19 6"/>,
  arrow: <path d="m3 11 18-8-8 18-2-8-8-2Z"/>, folder: <path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>,
  share: <><path d="M12 15V3m-4 4 4-4 4 4"/><path d="M7 10H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7a2 2 0 0 0-2-2h-1"/></>,
  up: <path d="m6 15 6-6 6 6"/>, down: <path d="m6 9 6 6 6-6"/>,
  spark: <path d="M12 2c0 7 3 10 10 10-7 0-10 3-10 10 0-7-3-10-10-10 7 0 10-3 10-10Z"/>,
}
function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">{icons[name]}</svg>
}
const landmarks = [
  <><path fill="currentColor" d="M4 11h24c-.8 6.7-5.6 11.3-12 11.3S4.8 17.7 4 11Z"/><ellipse cx="16" cy="11" rx="12" ry="3.8" fill="#FED69C"/><path d="M9 11c2-1.7 4.3 1.1 6.7-.1s4.5-1.4 7.3.1M8 5l15-2M10 7l15-2" fill="none" stroke="#813C26" strokeWidth="1.5" strokeLinecap="round"/><path d="M12 22h8v2h-8z" fill="currentColor"/></>,
  <><path d="M22 10h3a3.5 3.5 0 0 1 0 7h-3" fill="none" stroke="currentColor" strokeWidth="2.5"/><ellipse cx="15.5" cy="23" rx="12" ry="2.6" fill="#E9BB96"/><path d="M6 9h17v6a7 7 0 0 1-7 7h-3a7 7 0 0 1-7-7Z" fill="currentColor"/><ellipse cx="14.5" cy="9" rx="8.5" ry="3" fill="#FEDDB7"/><path d="M12 8.6c0-1.5 2.3-1.7 2.5-.4.6-1.3 2.9-1 2.9.4 0 1-2.9 2.1-2.9 2.1S12 9.5 12 8.6Z" fill="#A96541"/></>,
  <><path d="M6 9h5l2-4h7l2 4h4a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3v-9a3 3 0 0 1 3-3Z" fill="currentColor"/><circle cx="16.5" cy="16.5" r="6" fill="#DDF6FF"/><circle cx="16.5" cy="16.5" r="3.9" fill="#214D70"/><circle cx="15.2" cy="15.1" r="1.2" fill="#A9E1FA"/><rect x="23.5" y="11.5" width="3" height="2" rx="1" fill="#FEDE91"/></>,
  <><circle cx="23" cy="8" r="3.3" fill="#F6C766"/><path d="m2 24 9-17a1.3 1.3 0 0 1 2.3 0l4.1 8 2.4-4a1.3 1.3 0 0 1 2.2 0l8 13Z" fill="currentColor"/><path d="m8.5 12 3.6-6.7 4 7.6-2.6-1.4-2.1 2Z" fill="#EFF8DD"/><path d="M12 24 20 14l7 10Z" fill="#256544"/><path d="M3 24h26" stroke="#256544" strokeWidth="1.5" strokeLinecap="round"/></>,
  <><path d="M11 10V8a5 5 0 0 1 10 0v2" fill="none" stroke="#503464" strokeWidth="2.2"/><path d="M7 9h18l3 14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2Z" fill="currentColor"/><path d="M21 9h4l3 14a2 2 0 0 1-2 2h-5Z" fill="#503464"/><path d="M11 12v1.5a3.5 3.5 0 0 0 7 0V12" fill="none" stroke="#F3D8F9" strokeWidth="1.8" strokeLinecap="round"/></>,
  <><path d="m16 2 10 6v11l-10 6-10-6V8Z" fill="currentColor"/><path d="m16 7 2 5 5 2-5 2-2 5-2-5-5-2 5-2Z" fill="#FFF4CF"/><path d="m16 7 2 5-2 2-2-2Z" fill="#FFF"/></>,
]
function Landmark({cat,size=26}:{cat:number;size?:number}) {
  return <svg aria-hidden="true" viewBox="0 0 32 28" width={size} height={size} className="shrink-0" style={{color:categories[cat][1]}}>{landmarks[cat]}</svg>
}
function SourceMark({source,large=false}:{source:string;large?:boolean}) {
  if(source!=='Instagram'&&source!=='Threads')return null
  const instagram=source==='Instagram'
  return <span aria-hidden="true" className={`grid shrink-0 place-items-center text-white ${large?'size-12 rounded-[15px] border-2 border-white/60 shadow-lg':'size-[18px] rounded-[5px]'} ${instagram?'bg-[radial-gradient(circle_at_20%_110%,#ffd66b_9%,#dd3655_48%,#9634d7_82%)]':'bg-[#17151c]'}`}>
    <svg width={large?26:13} height={large?26:13} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">{instagram?<><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.7" r=".8" fill="currentColor" stroke="none"/></>:<path d="M20 8c-.9-3.2-3.4-5-7.4-5C7 3 4.2 6.6 4.2 12.1c0 5.6 2.9 9 8.1 9 4.4 0 7.4-2.3 7.4-5.4 0-3-2.7-4.7-6.1-4.7-2.9 0-4.5 1.1-4.5 2.8 0 1.6 1.4 2.6 3 2.6 2.5 0 3.7-2.1 3.7-5 0-2.7-1.4-4.2-3.6-4.2-1.5 0-2.5.6-3.2 1.6"/>}</svg>
  </span>
}
type Place = { id: number; name: string; cat: number; area: string; address: string; time: string; text: string; source: string; photo?: string; x: number; y: number; lat: number; lng: number; brandId?: string; branchName?: string }
const seed: Place[] = [
  { id: 1, name: '東門城', cat: 2, area: '新竹市東區', address: '新竹市東區中正路 75 號', time: '全天開放', text: '午後散步到東門城，從護城河旁拍過去剛剛好。推薦把這站和附近的老城美食排在一起！', source: 'Instagram', photo: 'gate', x: 55, y: 54, lat: 24.804, lng: 120.97 },
  { id: 2, name: '井井咖啡', cat: 1, area: '新竹市東區', address: '新竹市東區勝利路 9 號', time: '11:00–18:00', text: '老宅裡的安靜角落，喝杯咖啡再繼續逛新竹舊城。', source: 'Instagram', photo: 'cafe', x: 68, y: 42, lat: 24.801, lng: 120.97 },
  { id: 3, name: '都城隍廟・廟口小吃', cat: 0, area: '新竹市北區', address: '新竹市北區中山路 75 號', time: '小吃營業時間依店家而異', text: '來城隍廟一定要吃米粉和貢丸，從廟口一路逛進市場。', source: 'Threads', photo: 'food', x: 41, y: 64, lat: 24.805, lng: 120.965 },
  { id: 4, name: '十八尖山', cat: 3, area: '新竹市東區', address: '新竹市東區博愛街十八尖山入口', time: '全天開放', text: '不趕時間的話，早上來走步道看滿滿的綠意。', source: 'Instagram', x: 77, y: 73, lat: 24.794, lng: 120.985 },
  { id: 5, name: '南寮漁港', cat: 3, area: '新竹市北區', address: '新竹市北區南寮街', time: '全天開放', text: '在海邊吹風看夕陽，還可以租自行車沿著海岸線慢慢騎。', source: 'Threads', photo: 'harbor', x: 23, y: 32, lat: 24.848, lng: 120.929 },
  { id: 6, name: '巨城購物中心', cat: 4, area: '新竹市東區', address: '新竹市東區中央路 229 號', time: '11:00–21:30', text: '下雨天也能逛的好去處。', source: 'Instagram', x: 61, y: 25, lat: 24.811, lng: 120.975 },
  { id: 7, name: '新竹火車站', cat: 5, area: '新竹市東區', address: '新竹市東區中華路二段 445 號', time: '依車站公告', text: '從有百年歷史的新竹車站出發。', source: 'Threads', x: 54, y: 79, lat: 24.801, lng: 120.971 },
  { id: 8, name: '新竹公園', cat: 3, area: '新竹市東區', address: '新竹市東區公園路', time: '全天開放', text: '散步、看玻璃工藝，再沿著湖畔走一圈。', source: 'Instagram', x: 86, y: 51, lat: 24.801, lng: 120.98 },
  ...[
    { id: 9, name: '大稻埕・迪化街', cat: 4, area: '台北市大同區', address: '台北市大同區迪化街一段', time: '各店家時間不同', text: '從永樂市場出發，逛老屋、布行和街角的茶舖，最後走到河岸看夕陽。', source: 'Instagram', photo: 'dadaocheng', lat: 25.0561, lng: 121.5100 },
    { id: 10, name: '九份老街', cat: 2, area: '新北市瑞芳區', address: '新北市瑞芳區基山街', time: '各店家時間不同', text: '沿著階梯慢慢走，從茶樓遠眺山海，天色暗下來時再拍巷口的紅燈籠。', source: 'Threads', photo: 'jiufen', lat: 25.1099, lng: 121.8452 },
    { id: 11, name: '審計新村', cat: 4, area: '台中市西區', address: '台中市西區民生路 368 巷', time: '各店家時間不同', text: '老宿舍間藏著手作小店和咖啡，適合留一個下午慢慢逛。', source: 'Instagram', photo: 'shenji', lat: 24.1457, lng: 120.6631 },
    { id: 12, name: '神農街', cat: 2, area: '台南市中西區', address: '台南市中西區神農街', time: '街區開放，店家時間各異', text: '傍晚走進老巷，等燈籠亮起再拍木窗與騎樓；逛完可以接海安路。', source: 'Threads', photo: 'shennong', lat: 22.9971, lng: 120.1955 },
    { id: 13, name: '駁二藝術特區', cat: 5, area: '高雄市鹽埕區', address: '高雄市鹽埕區大勇路 1 號', time: '展館時間依官方公告', text: '看展、逛倉庫，也可以沿港邊散步，把大港橋排進同一趟行程。', source: 'Instagram', photo: 'pier2', lat: 22.6203, lng: 120.2814 },
    { id: 14, name: '七星潭', cat: 3, area: '花蓮縣新城鄉', address: '花蓮縣新城鄉七星潭海岸', time: '全天開放，依現場公告', text: '清晨到礫石海岸聽浪、看遠山。拍照時留在安全區域，不靠近浪線。', source: 'Threads', photo: 'qixingtan', lat: 24.0296, lng: 121.6318 },
  ].map(p=>({...p,x:50,y:50})),
]
const demoBrand = {id:'sunrise-coffee',name:'山日咖啡'}
const demoBranches: Place[] = [
  {id:15,branchName:'新竹東門店',area:'新竹市東區',address:'新竹市東區東門街 80 號',time:'10:00–18:00',x:58,y:60,lat:24.803,lng:120.971,photo:'cafe',source:'Instagram',text:'老城裡的咖啡館，適合安排在東門城散步之後。'},
  {id:16,branchName:'台北迪化店',area:'台北市大同區',address:'台北市大同區迪化街一段 75 號',time:'11:00–19:00',x:50,y:50,lat:25.0566,lng:121.5101,source:'Instagram',text:'逛完迪化街，可以在這裡留一站喝咖啡。'},
  {id:17,branchName:'台中審計店',area:'台中市西區',address:'台中市西區民生路 368 巷 12 號',time:'10:30–18:30',x:50,y:50,lat:24.1454,lng:120.6636,source:'Instagram',text:'適合和審計新村排在同一個下午。'},
].map(branch=>({...branch,name:`${demoBrand.name}・${branch.branchName}`,brandId:demoBrand.id,cat:1}))
function branchesFor(brandId?:string) {
  return demoBranches.filter(branch=>branch.brandId===brandId)
}
function siblingBranches(place:Place) {
  return branchesFor(place.brandId).filter(branch=>branch.id!==place.id)
}
const pendingSeed: Place[] = [
  {...demoBranches[0],id:93,name:demoBrand.name,branchName:undefined,address:'',area:'',time:'',source:'Threads',text:'示範貼文只提到山日咖啡，沒有說是哪一家分店。'},
  { ...seed[1], id: 91, name: '新竹老宅咖啡（店名待確認）', address: '', text: '巷子裡遇到的老宅咖啡，午後的光很美。', time: '' },
  { ...seed[4], id: 92, name: '新竹海邊打卡點（位置待確認）', address: '', text: '在新竹看海的地方，下次還想再來。' },
]
function candidateOptions(p:Place) {
  return p.id===91?[seed[1],seed[0]]:p.id===92?[seed[4],seed[7]]:[]
}
function pendingReasons(p:Place) {
  const branches=branchesFor(p.brandId)
  if(branches.length)return ['請選擇分店',`${branches.length} 家候選分店`]
  const count=candidateOptions(p).length
  return [
    ...(!p.name.trim()||p.name.includes('店名待確認')?['缺少店名']:[]),
    ...(!p.address.trim()?['缺少地址']:[]),
    ...(count?[`有 ${count} 個候選位置`]:[]),
  ]
}
const btn = 'inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 text-sm font-bold transition-colors'
const primary = `${btn} bg-app-action text-white hover:bg-app-action-hover disabled:bg-app-line disabled:text-app-muted`
const subtle = `${btn} border border-app-line bg-app-surface text-app-accent-ink hover:bg-app-tint`
const field = 'min-h-11 w-full rounded-xl border border-app-line bg-app-surface px-3 py-2.5 text-sm'
const countBadge = 'rounded-full bg-app-tint px-2.5 py-1 text-xs font-bold text-app-action-dark'
const panel = 'rounded-app-card border border-app-line bg-app-surface shadow-app-card'
const sortOptions = [['newest','從新到舊'],['oldest','從舊到新'],['name','依名稱排列']] as const
type PlaceSort = typeof sortOptions[number][0]
const placeNames=new Intl.Collator('zh-Hant-TW',{numeric:true})
function sortPlaces(items:Place[],order:PlaceSort) {
  return order==='newest'?[...items].reverse():order==='name'?[...items].sort((a,b)=>placeNames.compare(a.name,b.name)):items
}
function SortSelect({value,onChange,label}:{value:PlaceSort;onChange:(v:PlaceSort)=>void;label:string}) {
  return <select aria-label={label} className={`${field} min-w-0 font-bold`} value={value} onChange={event=>onChange(event.target.value as PlaceSort)}>{sortOptions.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select>
}
function PrimaryButton({ className = '', type = 'button', ...props }: ComponentPropsWithoutRef<'button'>) {
  return <button {...props} type={type} className={`${primary} ${className}`}/>
}
function PageTitle({ children }: { children: ReactNode }) {
  return <h1 className="font-display text-app-title font-extrabold break-words">{children}</h1>
}
type Point = Pick<Place, 'lat' | 'lng' | 'x' | 'y'>
const origin = { lat: 24.801, lng: 120.971, x: 48, y: 72 }
function distance(a: Point, b: Point) {
  const rad = Math.PI / 180
  const t = Math.sin((b.lat-a.lat)*rad/2)**2 + Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin((b.lng-a.lng)*rad/2)**2
  return 12742 * Math.asin(Math.sqrt(Math.min(1,t)))
}
function optimize(items: Place[], start: Point, end?: Point) {
  let best = items, score = Infinity
  function visit(order: Place[], rest: Place[], last: Point, cost: number) {
    if (cost >= score) return
    if (!rest.length) { const total = cost + (end ? distance(last,end) : 0); if (total < score) { score = total; best = order } return }
    rest.forEach((p, i) => visit([...order,p], rest.filter((_,j)=>j!==i), p, cost+distance(last,p)))
  }
  visit([],items,start,0)
  return best
}
const queryMaps = (p: Place) => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${p.lat},${p.lng}`)}`
const directions = (p: Point, start?: Point) => `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}${start ? `&origin=${start.lat},${start.lng}` : ''}&travelmode=walking`
function Photo({ place, className = '' }: { place: Place; className?: string }) {
  const [failed, setFailed] = useState(false)
  const c = categories[place.cat]
  return <div className={`relative isolate grid place-items-center overflow-hidden ${className}`} style={categoryTone(c[1],c[2],14)}><Landmark cat={place.cat} size={44}/>{place.photo && !failed && <Image fill sizes="393px" onError={()=>setFailed(true)} src={`/${place.photo}.webp`} alt={`${place.name}示意縮圖`} className="object-cover"/>}</div>
}
function categoryTone(color:string,ink:string,strength:number):CSSProperties {
  return {color:`light-dark(${ink}, color-mix(in srgb, ${color} 34%, #fff))`,backgroundColor:`color-mix(in srgb, ${color} ${strength}%, var(--color-app-surface))`}
}
function Badge({ cat }: { cat: number }) {
  const [name, color, ink] = categories[cat]
  return <span className="inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-xs font-bold" style={categoryTone(color,ink,10)}><Landmark cat={cat} size={17}/>{name}</span>
}
function MapPin({ cat, selected = false, stop }: { cat: number; selected?: boolean; stop?: number }) {
  const [,color,ink] = categories[cat]
  return <span aria-hidden="true" className="relative inline-flex size-11 items-center justify-center drop-shadow-[0_2px_3px_#29263a55]" style={{'--pin-edge':stop===undefined?(selected?ink:color):'var(--color-app-action)','--pin-fill':stop===undefined?'#fff':'var(--color-app-action)'} as CSSProperties}>
    <span className={`absolute bottom-[3px] size-2.5 rotate-45 rounded-[2px] border-r-2 border-b-2 border-(--pin-edge) bg-(--pin-fill) ${selected?'bottom-[1px]':''}`}/>
    <span className={`relative z-[1] grid place-items-center border-2 border-(--pin-edge) bg-(--pin-fill) text-white ${stop===undefined?'rounded-[12px]':'rounded-full'} ${selected?'size-[38px] ring-2 ring-white':'size-[33px]'}`}>{stop===undefined?<Landmark cat={cat} size={selected?29:25}/>:<span className="text-sm font-bold">{stop}</span>}</span>
  </span>
}
function Filters({ value, onChange }: { value: number; onChange: (v:number)=>void }) {
  return <div aria-label="景點分類" className="flex gap-2 overflow-x-auto py-1 [scrollbar-width:none]">
    {[['全部', 'var(--color-app-action)', 'var(--color-app-action-dark)'], ...categories].map(([label,color,ink],i)=><button key={label} aria-pressed={value===i-1} onClick={()=>onChange(i-1)} style={value===i-1 ? i===0 ? {background:color,color:'white',borderColor:color} : {...categoryTone(color,ink,18),borderColor:color} : undefined} className="inline-flex min-h-11 shrink-0 items-center gap-1.5 rounded-full border border-app-line bg-app-surface px-3.5 text-sm font-bold text-app-ink hover:bg-app-tint">{i===0?<Icon name="grid" size={16}/>:<Landmark cat={i-1} size={21}/>} {label}</button>)}
  </div>
}

const majorRoads = ['M-30 310Q170 240 420 254T1020 110','M70 430Q176 305 326 270T798 -25','M181 -30Q291 85 332 147T512 414','M266 409Q413 327 492 302T1000 268','M317 -20Q430 45 534 85T1005 90','M413 -18Q493 130 613 202T1010 349','M610 430Q593 276 733 200T966 -30','M782 432Q810 330 889 238T1024 188','M60 23Q242 83 410 73T745 93T1000 45','M0 398Q174 329 352 353T800 405T1032 361']
const minorRoads = Array.from({length:32},(_,i)=> {
  const x = i*35-310
  return `M${x} -15 Q${x+58} 103 ${x+155} 202 T${x+420} 415`
}).concat(Array.from({length:24},(_,i)=>{
  const y = i*24-104
  return `M-30 ${y} Q190 ${y+60} 382 ${y+38} T710 ${y-13} T1020 ${y-56}`
}))
function MapArt({ route, start, end }: { route?: Place[]; start?: Point; end?: Point }) {
  const points = [...(start ? [start] : []), ...(route || []), ...(end ? [end] : [])]
  const line = points.map(p=>`${p.x*10},${p.y*4}`).join(' ')
  return <svg aria-hidden="true" className="absolute inset-0 size-full" viewBox="0 0 1000 400" preserveAspectRatio="none">
    <defs><pattern id="fields" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(26)"><path d="M0 0v14" stroke="var(--map-street,#bad8b8)" strokeWidth="1"/></pattern></defs>
    <path fill="var(--map-land,#eef0e8)" d="M0 0h1000v400H0z"/>
    <path fill="var(--map-outline,#e4e9dc)" d="m155 56 91 14 79 39-28 37-148-34ZM300 15l102 5 25 36-99 24ZM701 20l145-22 15 48-71 28ZM989 83l11 137-56-15-23-63ZM32 301l200 22-43 77H0z"/>
    <path fill="var(--map-park,#d9e9d2)" d="M0 0h480l-48 25-125 13-44 34-132-8L0 111Zm1000 248v152H610l51-31 28-37 84-2 56-45 100 12Zm-141-99 27 9 6 44-43 12-23-32ZM117 284l56-10 48 30-54 30-62-24Z"/>
    <path fill="url(#fields)" opacity=".74" d="M0 0h465l-43 24-125 17-120 57L0 124Zm1000 255v145H650l47-54 61 14 84-45 117 7Z"/>
    <g fill="none" stroke="var(--map-street,#fdfdf8)" strokeWidth="2.3">{minorRoads.map(d=><path key={d} d={d}/>)}</g>
    <path fill="none" stroke="var(--map-waterway,#b8dff0)" strokeWidth="11" d="M-18 132C110 129 163 76 267 68S391 92 485 29 650 14 689-16"/>
    <path fill="none" stroke="var(--map-waterway,#bedfed)" strokeWidth="6" d="M-30 241C159 239 258 188 365 190S503 212 590 173 734 156 800 141 945 112 1030 137"/>
    <path fill="var(--map-waterway,#b8def0)" d="M0 0h225c-15 22-73 13-113 52S40 101 0 103Z"/>
    <g fill="none" stroke="var(--map-outline,#dfe2d6)" strokeWidth="8">{majorRoads.map(d=><path key={d} d={d}/>)}</g>
    <g fill="none" stroke="var(--map-road,#fffef5)" strokeWidth="6">{majorRoads.map(d=><path key={d} d={d}/>)}</g>
    <path fill="none" stroke="var(--map-highway,#eee1b8)" strokeWidth="4" d="M-32 357C136 195 300 183 420 160S593 119 733 145 899 161 1030 103"/>
    <path fill="none" stroke="var(--map-rail,#aebbb8)" strokeWidth="1.3" strokeDasharray="3 4" d="M160 415C275 317 412 323 550 309S749 247 921 203 992 195 1020 202"/>
    <g fill="var(--map-label,#51675c)" fontSize="13" fontWeight="600" letterSpacing="1"><text x="231" y="99">南寮</text><text x="344" y="137">北區</text><text x="511" y="146">新竹市</text><text x="698" y="274">東區</text><text x="816" y="332">十八尖山</text><text x="128" y="316">香山區</text><text x="902" y="72">頭前溪</text><text x="590" y="323" fontSize="10">新竹車站</text><text x="311" y="229" fontSize="10">延平路</text><text x="770" y="137" fontSize="10">東大路</text></g>
    {points.length>1 && <><polyline points={line} fill="none" stroke="var(--map-route-edge,white)" strokeWidth="8" strokeLinejoin="round"/><polyline points={line} fill="none" stroke="var(--map-route,var(--color-app-brand))" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round"/></>}
  </svg>
}
function MapView({ places, active, onPick, route, start, end, onPosition, compact=false }: {places:Place[]; active?:number; onPick?:(p:Place)=>void; route?:Place[]; start?:Point; end?:Point; onPosition?:(x:number,y:number)=>void; compact?:boolean}) {
  const [zoom,setZoom]=useState(1)
  const [center,setCenter]=useState(false)
  const pins=route||places
  const points=[...(start?[start]:[]),...pins,...(end?[end]:[])]
  const nationwide=!onPosition&&points.some(p=>!isHsinchu(p))
  const mapStyle=(p:Point)=>{const pos=nationwide?taiwanPoint(p):{x:p.x/100,y:p.y/100};return {left:`${pos.x*100}%`,top:`${pos.y*100}%`}}
  const line=nationwide?points.map(taiwanPoint).map(p=>`${p.x*340},${p.y*330}`).join(' '):''
  const region=nationwide?'台灣':'新竹'
  return <div className={`relative isolate overflow-hidden ${nationwide?'bg-[var(--map-sea,#e5e9f2)]':'bg-[#e6eddf]'} ${compact?'h-56':'h-[300px]'}`} aria-label={`${region}收藏地圖`}>
    <div className="absolute inset-0 transition-transform" style={{transform:`scale(${zoom})`, transformOrigin:center?'48% 72%':'50% 50%'}}>
      {nationwide?<><TaiwanArt/>{route&&points.length>1&&<svg aria-hidden="true" viewBox="0 0 340 330" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 size-full"><polyline points={line} fill="none" stroke="var(--map-route-edge,white)" strokeWidth="6" strokeLinejoin="round"/><polyline points={line} fill="none" stroke="var(--map-route,var(--color-app-brand))" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round"/></svg>}</>:<MapArt route={route} start={start} end={end}/>}
      {onPosition && <button type="button" aria-label="在地圖選擇位置；鍵盤可使用下方座標欄位" className="absolute inset-0 cursor-crosshair" onClick={e=>{const b=e.currentTarget.getBoundingClientRect();onPosition((e.clientX-b.left)*100/b.width,(e.clientY-b.top)*100/b.height)}}/>}
      {(start || center) && <span aria-label="起點" className="absolute z-10 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-app-start shadow" style={mapStyle(start||origin)}/>}
      {end && <span aria-label="終點" className="absolute z-10 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-app-end shadow" style={mapStyle(end)}/>}
      {pins.map((p,i)=>{
        const selected=p.id===active
        const marker=<MapPin cat={p.cat} selected={selected} stop={route ? i+1 : undefined}/>
        const style=mapStyle(p)
        const cls=`absolute flex size-11 -translate-x-1/2 -translate-y-[85%] items-center justify-center ${selected?'z-20':'z-[2]'}`
        return onPick?<button type="button" key={p.id} className={cls} style={style} aria-label={p.name} aria-pressed={selected} onClick={()=>onPick(p)}>{marker}{selected&&!route&&<span className="pointer-events-none absolute -top-[25px] whitespace-nowrap rounded-lg border border-app-line bg-app-surface px-2.5 py-1 text-xs font-bold shadow-sm">{p.name}</span>}</button>:<span key={p.id} className={`${cls} pointer-events-none`} style={style} aria-label={p.name}>{marker}</span>
      })}
    </div>
    {!compact && <><div className="absolute top-3 left-3 z-30 inline-flex items-center gap-1.5 rounded-lg border border-app-line bg-app-surface px-2.5 py-1.5 text-sm font-bold shadow-sm"><Icon name="pin" size={15}/>{region}</div><div className="absolute right-3 bottom-9 z-30 flex flex-col gap-2">
      <button type="button" aria-label={zoom===1?'放大地圖':'縮小地圖'} className={`${subtle} size-11 px-0 shadow-sm`} onClick={()=>setZoom(zoom===1?1.25:1)}>{zoom===1?<Icon name="plus" size={19}/>:<span className="text-xl">−</span>}</button>
      <button type="button" aria-label={nationwide?'回到台灣總覽':'以新竹車站為地圖中心'} aria-pressed={!nationwide&&center} className={`${subtle} size-11 px-0 shadow-sm ${center?'bg-app-tint':''}`} onClick={()=>{setCenter(!nationwide&&!center);setZoom(nationwide||center?1:1.18)}}><Icon name="locate" size={19}/></button>
    </div></>}
    <span className="absolute bottom-2 left-3 rounded-md bg-app-surface px-2 py-0.5 text-xs font-medium text-app-muted">示意地圖 · {region}</span>
  </div>
}
function TaiwanArt() {
  return <svg aria-hidden="true" viewBox="0 0 340 330" preserveAspectRatio="none" className="absolute inset-0 size-full">
      <path fill="var(--map-shore,#e9edf4)" d="M0 32C65 75 112 65 151 40S252 8 340 20V0H0ZM0 280C67 306 124 303 170 275S276 246 340 266v64H0Z"/>
      <path d="M241 25l14 3 9 10 15 8-7 9-12 4-10 16-3 16 4 19-7 24-12 24-6 22-13 20-9 18-9 31-8 20-4 20-11 8-9-14 1-17-8-15-12-11-13-16-13-12-9-17 2-19 7-19 7-12 10-18 12-9 9-17 17-14 11-15 19-12 9-16 16-8Z" fill="var(--map-land,#f8f8ef)" stroke="var(--map-rail,#b4c4bb)" strokeWidth="2"/>
      <path d="M218 73c-4 28-27 40-27 58s-11 27-20 48 0 50 5 71c7-9 8-28 23-47s20-46 32-66 3-50 0-66Z" fill="var(--map-park,#dde8d6)"/>
      <path d="M231 47c-14 20-31 22-47 46s-36 44-43 71-4 48 15 61l14 17M205 87c11-7 27-13 41-12m-70 77c20 6 39 12 53 9m-85 24 50 14" fill="none" stroke="var(--map-highway,#e0d5b8)" strokeWidth="2.5" strokeLinecap="round"/>
      <path d="m33 119 9-6 6 5-7 7-9-1Zm54 51 7-3 6 5-5 8-8-3Zm4 14 6-3 4 6-8 4Zm37-129 5-2 4 4-5 4Z" fill="var(--map-land,#f8f8ef)" stroke="var(--map-rail,#b4c4bb)"/>
      <g fill="var(--map-label,#536471)" fontSize="13" fontWeight="600"><text x="52" y="222">台灣海峽</text><text x="259" y="78">台北</text><text x="121" y="145">台中</text><text x="121" y="250">高雄</text><text x="237" y="172">花蓮</text><text x="63" y="163">澎湖</text></g>
  </svg>
}
type MapXY = {x:number;y:number}
type Camera = MapXY & {zoom:number}
const fullTaiwan:Camera={x:.5,y:.5,zoom:1}
const localExtent={x:.325,y:.135,w:.39,h:.34}
const pinZoom=2.5
const inTaiwan=(p:Place)=>p.lat>=21.8&&p.lat<=25.5&&p.lng>=118&&p.lng<=122.2
const isHsinchu=(p:Point)=>p.lat>=24.74&&p.lat<=24.9&&p.lng>=120.86&&p.lng<=121.06
const clamp=(value:number,low:number,high:number)=>Math.max(low,Math.min(high,value))
const normalizeSearch=(value:string)=>value.toLowerCase().replaceAll('臺','台')
function locationOf(p:Place) {
  const parse=(value:string)=>normalizeSearch(value.trim()).match(/^(.{2,3}?[縣市])(?:\s*(.{1,4}?[區鄉鎮市]))?/)
  const area=parse(p.area)
  const address=parse(p.address)
  const city=area?.[1]||address?.[1]||'其他地區'
  return {city,district:area?.[2]||(address?.[1]===city?address?.[2]:undefined)||''}
}
const cityOf=(p:Place)=>locationOf(p).city
const districtOf=(p:Place)=>locationOf(p).district
function taiwanPoint(p:Point):MapXY {
  return {x:clamp(.414+(p.lng-120.3)*.24,.085,.91),y:clamp(.08+(25.25-p.lat)*.26,.07,.93)}
}
function worldPoint(p:Place):MapXY {
  return isHsinchu(p)
    ? {x:localExtent.x+localExtent.w*p.x/100,y:localExtent.y+localExtent.h*p.y/100}
    : taiwanPoint(p)
}
function withinCamera(point:MapXY,camera:Camera) {
  return Math.abs(point.x-camera.x)*camera.zoom<=.5&&Math.abs(point.y-camera.y)*camera.zoom<=.5
}
function areaGroups(places:Place[]) {
  const groups=new Map<string,{points:MapXY[]; count:number}>()
  places.forEach(p=>{
    const label=cityOf(p).replace(/[縣市]$/,'')
    const group=groups.get(label)||{points:[],count:0}
    group.points.push(worldPoint(p));group.count++;groups.set(label,group)
  })
  return [...groups].map(([label,group])=>({label,count:group.count,x:group.points.reduce((sum,p)=>sum+p.x,0)/group.count,y:group.points.reduce((sum,p)=>sum+p.y,0)/group.count}))
}
function ExplorerMap({places,active,onPick,camera,onCamera}:{places:Place[];active?:number;onPick:(p:Place)=>void;camera:Camera;onCamera:(value:Camera)=>void}) {
  const surface=useRef<HTMLDivElement>(null)
  const live=useRef(camera)
  const cameraChange=useRef(onCamera)
  live.current=camera
  cameraChange.current=onCamera
  const pointers=useRef(new Map<number,MapXY>())
  const traveled=useRef(false)
  const firstPoint=useRef<MapXY|undefined>(undefined)
  const lastTap=useRef<(MapXY&{time:number})|undefined>(undefined)
  const lastTouch=useRef(-Infinity)
  const [moving,setMoving]=useState(false)
  const detailed=camera.zoom>=pinZoom
  function put(next:Camera) {
    const zoom=clamp(next.zoom,1,7)
    const edge=.5/zoom
    live.current={zoom,x:clamp(next.x,edge,1-edge),y:clamp(next.y,edge,1-edge)}
    cameraChange.current(live.current)
  }
  function zoomAround(factor:number,from:MapXY={x:.5,y:.5},to:MapXY=from) {
    const {x,y,zoom}=live.current
    const next=clamp(zoom*factor,1,7)
    put({zoom:next,x:x+(from.x-.5)/zoom-(to.x-.5)/next,y:y+(from.y-.5)/zoom-(to.y-.5)/next})
  }
  function fraction(point:MapXY, box:DOMRect):MapXY {return {x:(point.x-box.left)/box.width,y:(point.y-box.top)/box.height}}
  useEffect(()=>{
    const node=surface.current
    if(!node)return
    function wheel(e:WheelEvent) {
      e.preventDefault()
      const factor=Math.exp(-clamp(e.deltaY,-110,110)*(e.deltaMode===1?.025:.007))
      zoomAround(factor,fraction({x:e.clientX,y:e.clientY},node!.getBoundingClientRect()))
    }
    node.addEventListener('wheel',wheel,{passive:false})
    return ()=>node.removeEventListener('wheel',wheel)
  },[])
  function pointerDown(e:ReactPointerEvent<HTMLDivElement>) {
    if(e.button!==0)return
    if(e.pointerType==='touch')lastTouch.current=performance.now()
    const point={x:e.clientX,y:e.clientY}
    if(!pointers.current.size){traveled.current=false;firstPoint.current=point}
    pointers.current.set(e.pointerId,point)
    if(pointers.current.size>1){traveled.current=true;lastTap.current=undefined;setMoving(true);e.currentTarget.setPointerCapture(e.pointerId)}
  }
  function pointerMove(e:ReactPointerEvent<HTMLDivElement>) {
    const old=pointers.current.get(e.pointerId)
    if(!old)return
    const point={x:e.clientX,y:e.clientY}
    const start=firstPoint.current||old
    if(!traveled.current&&Math.hypot(point.x-start.x,point.y-start.y)<5)return
    traveled.current=true;setMoving(true)
    if(!e.currentTarget.hasPointerCapture(e.pointerId)) e.currentTarget.setPointerCapture(e.pointerId)
    const box=e.currentTarget.getBoundingClientRect()
    const second=[...pointers.current].find(([id])=>id!==e.pointerId)?.[1]
    pointers.current.set(e.pointerId,point)
    if(second){
      const before=Math.hypot(old.x-second.x,old.y-second.y)
      const after=Math.hypot(point.x-second.x,point.y-second.y)
      if(before>4)zoomAround(after/before,fraction({x:(old.x+second.x)/2,y:(old.y+second.y)/2},box),fraction({x:(point.x+second.x)/2,y:(point.y+second.y)/2},box))
    }else{
      const {x,y,zoom}=live.current
      put({zoom,x:x-(point.x-old.x)/box.width/zoom,y:y-(point.y-old.y)/box.height/zoom})
    }
  }
  function pointerDone(e:ReactPointerEvent<HTMLDivElement>) {
    if(!pointers.current.delete(e.pointerId))return
    if(pointers.current.size)return
    setMoving(false)
    if(e.type!=='pointerup'||traveled.current||e.pointerType!=='touch'||(e.target as HTMLElement).closest('button')){lastTap.current=undefined;return}
    const point={x:e.clientX,y:e.clientY,time:performance.now()}
    const last=lastTap.current
    if(last&&point.time-last.time<325&&Math.hypot(point.x-last.x,point.y-last.y)<28){
      zoomAround(1.75,fraction(point,e.currentTarget.getBoundingClientRect()));lastTap.current=undefined
    }else lastTap.current=point
  }
  const position=(p:MapXY)=>({left:`${(0.5+(p.x-camera.x)*camera.zoom)*100}%`,top:`${(0.5+(p.y-camera.y)*camera.zoom)*100}%`})
  const visible=(p:MapXY)=>withinCamera(p,camera)
  const groups=areaGroups(places)
  const pairedNorth=camera.zoom<1.7&&groups.some(g=>g.label==='台北')&&groups.some(g=>g.label==='新北')
  return <div className="relative h-[290px] isolate overflow-hidden bg-[var(--map-sea,#e5e9f2)]">
    <div ref={surface} role="region" aria-label="台灣收藏地圖，可拖曳及縮放" aria-describedby="map-gesture-help" tabIndex={0}
      onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={pointerDone} onPointerCancel={pointerDone}
      onPointerLeave={e=>{if(!e.currentTarget.hasPointerCapture(e.pointerId))pointerDone(e)}}
      onClickCapture={e=>{if(e.detail>0&&traveled.current){e.preventDefault();e.stopPropagation()}}}
      onDoubleClick={e=>{if((e.target as HTMLElement).closest('button')||performance.now()-lastTouch.current<500)return;zoomAround(1.75,fraction({x:e.clientX,y:e.clientY},e.currentTarget.getBoundingClientRect()))}}
      onKeyDown={e=>{
        if(e.target!==e.currentTarget)return
        const {x,y,zoom}=live.current
        const step=.13/zoom
        if(e.key==='ArrowLeft') put({x:x-step,y,zoom})
        else if(e.key==='ArrowRight') put({x:x+step,y,zoom})
        else if(e.key==='ArrowUp') put({x,y:y-step,zoom})
        else if(e.key==='ArrowDown') put({x,y:y+step,zoom})
        else if(e.key==='+'||e.key==='=') zoomAround(1.55)
        else if(e.key==='-') zoomAround(1/1.55)
        else if(e.key==='Home') put(fullTaiwan)
        else return
        e.preventDefault()
      }}
      className={`absolute inset-0 touch-none select-none focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-app-action-dark ${moving?'cursor-grabbing':'cursor-grab'}`}>
      <div className="pointer-events-none absolute inset-0 origin-top-left" style={{transform:`translate(${(0.5-camera.x*camera.zoom)*100}%,${(0.5-camera.y*camera.zoom)*100}%) scale(${camera.zoom})`}}>
        <TaiwanArt/>
        {detailed&&Math.hypot(camera.x-.53,camera.y-.31)<.145&&places.some(isHsinchu)&&<div className="absolute overflow-hidden rounded-[3%] outline outline-white/80" style={{left:`${localExtent.x*100}%`,top:`${localExtent.y*100}%`,width:`${localExtent.w*100}%`,height:`${localExtent.h*100}%`}}><MapArt/></div>}
      </div>
      {!detailed&&groups.filter(visible).map(g=>{
        const labelPoint=pairedNorth&&g.label==='台北'?{...g,x:g.x-.08}:pairedNorth&&g.label==='新北'?{...g,x:g.x+.052,y:g.y+.08}:g
        return <button type="button" key={g.label} aria-label={`${g.label}，${g.count} 個收藏地點，放大查看`} onClick={()=>put({...g,zoom:3})} style={position(labelPoint)} className="absolute flex min-h-11 -translate-x-1/2 -translate-y-1/2 items-center gap-1.5 whitespace-nowrap rounded-full border-2 border-app-surface bg-app-action px-2.5 text-sm font-bold text-white shadow-lg">{g.label}<span className="rounded-full bg-app-surface px-1.5 text-xs text-app-action-dark">{g.count}</span></button>
      })}
      {detailed&&places.map(p=>({p,point:worldPoint(p)})).filter(({point})=>visible(point)).map(({p,point})=><button type="button" key={p.id} aria-label={p.name} aria-pressed={active===p.id} onClick={()=>onPick(p)} className={`absolute size-11 -translate-x-1/2 -translate-y-1/2 ${active===p.id?'z-10':''}`} style={position(point)}><MapPin cat={p.cat} selected={active===p.id}/></button>)}
    </div>
    <span className="pointer-events-none absolute top-3 left-3 inline-flex items-center gap-1.5 rounded-lg bg-app-surface px-2.5 py-1.5 text-sm font-bold shadow-sm"><Icon name="map" size={16}/>{camera.zoom===1?'台灣總覽':detailed?'景點圖釘':'區域群組'}</span>
    <div className="absolute right-3 bottom-4 z-30 grid gap-1 rounded-2xl border border-app-line bg-app-surface p-1 shadow-md">
      <button type="button" disabled={camera.zoom>=7} onClick={()=>zoomAround(1.6)} aria-label="放大地圖" className="grid size-11 place-items-center rounded-xl text-app-action-dark hover:bg-app-tint disabled:text-app-muted/50"><Icon name="plus" size={19}/></button>
      <button type="button" disabled={camera.zoom<=1} onClick={()=>zoomAround(1/1.6)} aria-label="縮小地圖" className="grid size-11 place-items-center rounded-xl text-xl font-bold text-app-action-dark hover:bg-app-tint disabled:text-app-muted/50">−</button>
    </div>
    <span className="pointer-events-none absolute bottom-3 left-3 rounded-md bg-app-surface px-2 py-0.5 text-xs font-medium text-app-muted">示意地圖 · 台灣</span>
  </div>
}
function BranchCount({place}:{place:Place}) {
  const count=siblingBranches(place).length
  return count>0?<span className="mt-1 inline-flex items-center gap-1 text-sm font-bold text-app-action-dark"><Icon name="pin" size={15}/>另有 {count} 家分店</span>:null
}
function PlaceCard({ p, open, compact=false }: {p:Place;open:()=>void;compact?:boolean}) {
  if(compact) return <button onClick={open} className={`${panel} flex min-h-24 items-center gap-3 p-2.5 text-left hover:border-app-wisteria`}>
    <Photo place={p} className="size-20 shrink-0 rounded-xl"/>
    <div className="min-w-0 flex-1"><h3 className="font-display text-lg leading-snug font-extrabold">{p.name}</h3><div className="mt-1 flex flex-wrap items-center gap-1.5 text-app-caption text-app-muted"><Badge cat={p.cat}/><span>{p.area}</span></div><p className="mt-1 text-app-caption text-app-muted">{p.time||'時間待確認'}</p><BranchCount place={p}/></div>
    <span className="flex shrink-0 flex-col items-center gap-2 text-app-muted"><span role="img" aria-label={`來源：${p.source}`}><SourceMark source={p.source}/></span><Icon name="right" size={16}/></span>
  </button>
  return <button onClick={open} className={`${panel} group overflow-hidden text-left hover:border-app-wisteria`}>
    <div className="relative"><Photo key={p.id} place={p} className="h-32"/><span role="img" aria-label={`來源：${p.source}`} className="absolute top-2.5 right-2.5 rounded-lg bg-white p-1.5 shadow-sm"><SourceMark source={p.source}/></span></div>
    <div className="p-3.5"><div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-display text-[22px] leading-tight font-extrabold group-hover:text-app-action-dark">{p.name}</h3><Badge cat={p.cat}/></div><div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-sm text-app-muted"><span className="inline-flex items-center gap-1"><Icon name="pin" size={15}/>{p.area}</span><span className="inline-flex items-center gap-1"><Icon name="clock" size={15}/>{p.time || '時間待確認'}</span></div><BranchCount place={p}/></div>
  </button>
}
function OtherBranches({place,places,open}:{place:Place;places:Place[];open:(p:Place)=>void}) {
  const branches=siblingBranches(place)
  if(!branches.length)return null
  return <section aria-labelledby="other-branches" className={`${panel} p-4`}>
    <div className="flex items-center justify-between gap-2"><h2 id="other-branches" className="font-display text-xl font-extrabold">其他分店</h2><span className={countBadge}>{branches.length} 家</span></div>
    <p className="mt-1 text-sm text-app-muted">選擇分店查看地址與營業時間。</p>
    <ul className="mt-2 divide-y divide-app-line">{branches.map(branch=>{
      const saved=places.find(p=>p.id===branch.id)
      return <li key={branch.id}><button type="button" onClick={()=>open(saved||branch)} className="flex min-h-16 w-full items-center gap-2 rounded-lg px-1 py-2 text-left hover:bg-app-tint">
        <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-app-tint text-app-action-dark"><Icon name="pin" size={18}/></span>
        <span className="min-w-0 flex-1"><span className="block text-sm font-extrabold">{branch.branchName}</span><span className="block text-sm text-app-muted">{branch.address}</span></span>
        <span className={saved?countBadge:'shrink-0 text-xs font-bold text-app-muted'}>{saved?'已收藏':'未收藏'}</span><Icon name="right" size={15}/>
      </button></li>
    })}</ul>
  </section>
}
function ConfirmBranch({pending,places,confirm,cancel}:{pending:Place;places:Place[];confirm:(branch:Place)=>void;cancel:()=>void}) {
  const [choice,setChoice]=useState<number>()
  const branches=branchesFor(pending.brandId)
  const branch=branches.find(item=>item.id===choice)
  const alreadySaved=!!branch&&places.some(p=>p.id===branch.id)
  return <form onSubmit={event=>{event.preventDefault();if(branch)confirm({...branch,source:pending.source,text:pending.text})}} className={`${panel} space-y-4 p-4`}>
    <div className="rounded-xl bg-app-tint p-3"><p className="flex items-center gap-2 text-sm font-bold text-app-action-dark"><SourceMark source={pending.source}/>{pending.source} · 示範貼文</p><p className="mt-1 text-sm text-app-muted">{pending.text}</p></div>
    <fieldset className="min-w-0">
      <legend className="font-display text-lg font-extrabold">{pending.name}</legend>
      <p className="mb-3 text-sm text-app-muted">比對貼文與下列地址，選出你想收藏的分店。</p>
      <div className="grid gap-2">{branches.map(item=><label key={item.id} className={`flex min-h-16 cursor-pointer items-center gap-2.5 rounded-xl border p-3 ${choice===item.id?'border-app-wisteria bg-app-tint':'border-app-line hover:bg-app-tint'}`}>
        <input type="radio" name="branch" required checked={choice===item.id} onChange={()=>setChoice(item.id)} className="size-5 shrink-0 accent-app-brand"/>
        <span className="min-w-0 flex-1"><span className="block text-sm font-extrabold">{item.branchName}</span><span className="block text-sm text-app-muted">{item.address}</span></span>
        {places.some(p=>p.id===item.id)&&<span className={countBadge}>已收藏</span>}
      </label>)}</div>
    </fieldset>
    <div className="flex flex-wrap gap-2"><PrimaryButton type="submit" disabled={!branch}><Icon name="check" size={17}/>{alreadySaved?'確認，不重複收藏':'確認並收藏分店'}</PrimaryButton><button type="button" onClick={cancel} className={subtle}>取消</button></div>
  </form>
}
const palette = [
  ['薄藤', '#C8C3E1', 'bg-app-accent'],
  ['藤紫', '#958BCA', 'bg-app-wisteria'],
  ['藤納戶・主色', '#69699F', 'bg-app-brand'],
  ['藤鼠', '#6E74A4', 'bg-app-wisteria-gray'],
  ['背景', '#F8F7FB', 'bg-app-canvas'],
  ['卡片', '#FFFFFF', 'bg-app-surface'],
  ['分隔線', '#E7E4F0', 'bg-app-line'],
  ['主要文字', '#25243A', 'bg-app-ink'],
  ['次要文字', '#575471', 'bg-app-muted'],
  ['選取底色', '#EEEBF7', 'bg-app-tint'],
  ['起點', '#34C759', 'bg-app-start'],
  ['終點', '#FF3B30', 'bg-app-end'],
]
const typography = [
  ['襯線標題', '32 / 40', 'font-display text-app-title font-extrabold', '我的景點地圖'],
  ['內文', '16 / 24', 'text-app-body font-medium', '新竹市東區中正路 75 號'],
  ['說明', '14 / 20', 'text-app-caption font-medium text-app-muted', '營業資訊依店家公告為準。'],
]
const screenList = ['Home · 收藏清單', 'Plan · 路線規劃', 'Plan · 已儲存與歷史紀錄', 'Map · 台灣收藏地圖', '地點詳情與路線結果', '待確認與修正地點', '匯入成功彈窗']
const appearances = [
  {id:'light',name:'淺色',icon:'sun',preview:'border-[#E7E4F0] bg-[#F8F7FB] text-[#25243A]'},
  {id:'dark',name:'深色',icon:'moon',preview:'border-[#433952] bg-[#171421] text-[#F7F1FF]'},
] as const
const typefaces = [
  {id:'jakarta',name:'Plus Jakarta Sans',description:'字形圓潤，適合輕鬆的旅遊風格。',sample:'font-jakarta'},
  {id:'system',name:'系統字體',description:'在 iPhone 使用 SF Pro，保留原生介面的感覺。',sample:'font-ios'},
] as const
type Appearance = typeof appearances[number]['id']
type Typeface = typeof typefaces[number]['id']
const darkSwatches:Record<string,string> = {'bg-app-accent':'#383052','bg-app-canvas':'#171421','bg-app-surface':'#211C30','bg-app-line':'#433952','bg-app-ink':'#F7F1FF','bg-app-muted':'#C2B8D5','bg-app-tint':'#302941'}
function AppearanceChoices({appearance,onChange}:{appearance:Appearance;onChange:(value:Appearance)=>void}) {
  return <div role="group" aria-label="外觀風格" className="grid grid-cols-2 gap-2">{appearances.map(option=><button key={option.id} type="button" aria-pressed={appearance===option.id} onClick={()=>onChange(option.id)} className={`rounded-xl border p-2 text-left text-app-caption font-bold ${appearance===option.id?'border-app-wisteria bg-app-tint text-app-action-dark':'border-app-line hover:bg-app-tint'}`}><span className={`mb-2 flex h-12 items-center justify-between rounded-lg border px-2 ${option.preview}`}><Icon name={option.icon} size={17}/><span className="h-1.5 w-8 rounded-full bg-app-brand"/></span><span className="flex items-center justify-between gap-1">{option.name}{appearance===option.id&&<Icon name="check" size={16}/>}</span></button>)}</div>
}
function StyleGuide({ appearance, typeface, setAppearance, setTypeface, openExample, tryButton }: { appearance:Appearance; typeface:Typeface; setAppearance:(value:Appearance)=>void; setTypeface:(value:Typeface)=>void; openExample: () => void; tryButton: () => void }) {
  return <div className="space-y-4">
    <div className="rounded-app-card bg-app-accent p-4">
      <p className="mb-1 text-app-caption font-bold text-app-accent-ink">景點收藏 · iPhone 16</p>
      <PageTitle>Style · 設計規範</PageTitle>
      <p className="mt-1 text-app-caption text-app-accent-ink">給組員和開發者查閱的配色、字體與元件範例。</p>
    </div>
    <section className={`${panel} p-4`}>
      <h2 className="text-app-body font-bold">外觀風格</h2>
      <p className="mt-1 text-app-caption text-app-muted">選擇後會立即套用到整個原型。</p>
      <div className="mt-3"><AppearanceChoices appearance={appearance} onChange={setAppearance}/></div>
    </section>
    <section className={`${panel} space-y-3 p-4`}>
      <div><h2 className="text-app-body font-bold">英文介面字體</h2><p className="mt-1 text-app-caption text-app-muted">點選即時比較分頁與介面文字。襯線標題不受此設定影響。</p></div>
      <div role="group" aria-label="英文字體" className="grid gap-2">{typefaces.map(option=><button key={option.id} type="button" aria-pressed={typeface===option.id} onClick={()=>setTypeface(option.id)} className={`rounded-xl border p-3 text-left ${typeface===option.id?'border-app-wisteria bg-app-tint':'border-app-line hover:bg-app-tint'}`}><span className="flex items-center justify-between gap-2 text-app-caption font-bold text-app-action-dark">{option.name}{typeface===option.id&&<Icon name="check" size={16}/>}</span><span lang="en" className={`mt-1 block text-xl font-extrabold tracking-tight ${option.sample}`}>Home · Plan · Map</span><span className="mt-1 block text-app-caption text-app-muted">{option.description}</span></button>)}</div>
    </section>
    <section className={`${panel} p-4`}>
      <h2 className="text-app-body font-bold">品牌色與灰階</h2>
      <ul className="mt-3 grid grid-cols-2 gap-3">
        {palette.map(([label,hex,swatch])=><li className="flex items-center gap-2" key={label}><span aria-hidden="true" className={`size-8 shrink-0 rounded-lg border border-app-line ${swatch}`}/><span className="text-app-caption"><span className="block">{label}</span><code className="block text-app-muted">{appearance==='dark'?darkSwatches[swatch]||hex:hex}</code></span></li>)}
      </ul>
    </section>
    <section className={`${panel} p-4`}>
      <h2 className="text-app-body font-bold">分類色 · 標籤與地圖釘</h2>
      <ul className="mt-2 grid grid-cols-2 gap-x-3 gap-y-2">
        {categories.map(([label,color],i)=><li className="flex items-center gap-1" key={label}><MapPin cat={i}/><div><Badge cat={i}/><code className="mt-0.5 block pl-1 text-app-caption text-app-muted">{color}</code></div></li>)}
      </ul>
    </section>
    <section className={`${panel} space-y-3 p-4`}>
      <div><h2 className="text-app-body font-bold">字體與文字層級</h2><p className="text-app-caption text-app-muted">頁名與景點名稱採 Noto Serif TC／Playfair Display；內文與操作文字維持無襯線，中文用蘋方或 Noto Sans TC。</p></div>
      {typography.map(([name,metrics,classes,text])=><div key={name} className="border-t border-app-line pt-2"><p className="text-app-caption text-app-muted">{name} · {metrics}（字級／行高）</p><p className={classes}>{text}</p></div>)}
    </section>
    <section className={`${panel} grid gap-3 p-4`}>
      <div><h2 className="text-app-body font-bold">共用元件</h2><p className="text-app-caption text-app-muted">地點卡片、標籤、圖釘和主要按鈕與原型共用。</p></div>
      <PlaceCard p={seed[0]} open={openExample}/>
      <PrimaryButton onClick={tryButton}><Icon name="check" size={17}/>試用主要按鈕</PrimaryButton>
    </section>
    <section className={`${panel} p-4`}>
      <h2 className="text-app-body font-bold">畫面清單</h2>
      <ol className="mt-2 list-decimal space-y-1 pl-6 text-app-caption text-app-muted">{screenList.map(screen=><li key={screen}>{screen}</li>)}</ol>
    </section>
  </div>
}
function Modal({ children, close, immersive=false }: {children:ReactNode;close:()=>void;immersive?:boolean}) {
  const dialog=useRef<HTMLDialogElement>(null)
  useEffect(()=>{dialog.current?.showModal()},[])
  return <dialog ref={dialog} aria-labelledby="dialog-title" onCancel={e=>{e.preventDefault();close()}} onClick={e=>{if(e.target===e.currentTarget) close()}} className={`fixed inset-0 m-auto max-h-[calc(100dvh-24px)] overflow-y-auto rounded-3xl border border-app-line bg-app-surface p-0 font-app text-app-ink shadow-xl backdrop:bg-transparent ${immersive?'w-[calc(min(100vw,393px)-20px)]':'w-[calc(min(100vw,393px)-32px)]'}`}><div className={`relative ${immersive?'':'p-5'}`}><button autoFocus onClick={close} aria-label="關閉" className={`${subtle} absolute top-3 right-3 z-20 size-11 rounded-full px-0`}><Icon name="close"/></button>{children}</div></dialog>
}
type Tab = 'home'|'route'|'map'|'inbox'
type Trip = { id:number; name:string; folder:string; stops:Place[]; start:Point; end?:Point; createdAt:number }
const tabs: [Tab,string,string][] = [['home','Home','home'],['route','Plan','route'],['map','Map','map'],['inbox','待確認','inbox']]
const sources = ['全部', 'Instagram', 'Threads'] as const
const routeSections = [['plan','規劃路線'],['saved','已儲存'],['history','歷史紀錄']] as const
type RouteSection = typeof routeSections[number][0]
const tripDate = new Intl.DateTimeFormat('zh-TW', {month:'numeric',day:'numeric',hour:'numeric',minute:'2-digit'})
const guideTopics = [
  {id:'import', icon:'plus', title:'匯入一則貼文', summary:'把 IG 或 Threads 連結存進待確認', action:'開啟匯入貼文', entry:'App 右上角', steps:[
    ['複製貼文連結','在 Instagram 或 Threads 開啟貼文，複製連結。'],
    ['開啟「匯入貼文」','回到 App，點右上角的「匯入貼文」，把連結貼進欄位。'],
    ['點「加入待確認」','可以立即確認這筆地點，也可以稍後到底部的「待確認」補資料。'],
  ], tip:'匯入只會保存連結，不會自動讀取貼文或帶入店名。'},
  {id:'inbox', icon:'inbox', title:'確認待辦地點', summary:'補上店名和地址，正式加入收藏', action:'前往待確認', entry:'底部「待確認」', steps:[
    ['打開「待確認」','找到要整理的貼文，點「補齊地點資訊」。有多家分店時，點「選擇分店」，核對地址。'],
    ['補齊景點資料','填上店名、地區和地址，選擇分類並核對位置。'],
    ['點「確認並加入收藏」','完成後，就能在 Home 的收藏清單找到這個地點。'],
  ]},
  {id:'home', icon:'home', title:'找回收藏的景點', summary:'用關鍵字或地區縮小範圍', action:'前往我的收藏', entry:'底部「Home」', steps:[
    ['輸入關鍵字','在 Home 的搜尋欄輸入店名、地址或貼文關鍵字。'],
    ['選擇地區或分類','可以先選縣市、行政區；也可展開「篩選與排序」選來源或分類。'],
    ['打開景點卡片','查看地址、營業時間和原始貼文資訊。'],
  ]},
  {id:'map', icon:'map', title:'在地圖上找景點', summary:'看同一帶的收藏，挑幾站排行程', action:'前往收藏地圖', entry:'底部「Map」', steps:[
    ['放大想看的區域','在 Map 點區域群組或用 ＋／− 縮放，再點圖釘看景點。'],
    ['查看「探索收藏」','往下滑看清單；想看畫面以外的景點，切換「不限地圖範圍」。'],
    ['把景點加進路線','在清單點「加入」，再打開底部的 Plan。'],
  ], tip:'App 內是示意地圖。實際導航請從景點詳情或路線結果開啟 Google Maps。'},
  {id:'route', icon:'route', title:'安排並分享路線', summary:'選站點、換順序、把路線傳給朋友', action:'前往行程規劃', entry:'底部「Plan」', steps:[
    ['勾選景點','在 Plan 最多可選 8 個景點。需要時，展開「調整起點與終點」。'],
    ['點「規劃路線」','在結果用上下箭頭調整順序，或點「導航」開啟 Google Maps。'],
    ['分享或儲存','點「分享路線給朋友」可複製行程；點「儲存路線」後，可在「已儲存」回看。'],
  ], tip:'路線以直線距離估算。已儲存路線和歷史紀錄只保留在本次預覽，重整後會清空。'},
  {id:'journal', icon:'camera', title:'寫筆記或加照片', summary:'把旅遊回憶留在景點詳情', action:'打開東門城範例', entry:'Home 的景點卡片', steps:[
    ['打開景點詳情','從 Home 點一張景點卡片，往下找到「我的旅遊紀錄」。'],
    ['寫下筆記','輸入想記下的內容，再點「儲存筆記」。'],
    ['點「加入照片」','每個景點最多 8 張、每張最多 10 MB。要刪除時，點「移除」再確認。'],
  ], tip:'筆記和照片只存在目前的瀏覽器，不會上傳或跨裝置同步。'},
] as const
type GuideTopic = typeof guideTopics[number]['id']

function GuideMarker({number}:{number:number}) {
  return <span aria-hidden="true" className="grid size-6 shrink-0 place-items-center rounded-full bg-app-action text-sm font-extrabold text-white ring-2 ring-app-surface">{number}</span>
}

function GuideTarget({number,icon,children}:{number:number;icon?:string;children:ReactNode}) {
  return <div className="flex min-h-8 items-center gap-1.5 rounded-lg bg-app-tint px-2 py-1 text-sm font-bold text-app-action-dark ring-1 ring-app-action">
    <GuideMarker number={number}/>{icon&&<Icon name={icon} size={15}/>}<span className="min-w-0">{children}</span>
  </div>
}

function GuideScene({topic}:{topic:GuideTopic}) {
  const activeTab=topic==='journal'?'home':topic
  const headings:Record<Exclude<GuideTopic,'import'>,string>={inbox:'待確認',home:'我的收藏',map:'收藏地圖',route:'行程規劃',journal:'東門城'}
  return <figure data-guide-scene={topic} className="rounded-2xl border border-app-line bg-app-tint px-2 py-3">
    <div aria-hidden="true" className="mx-auto w-full max-w-[254px] overflow-hidden rounded-[25px] border-[3px] border-app-frame bg-app-canvas shadow-lg">
      <div className="grid h-5 place-items-center bg-app-surface"><span className="h-1.5 w-12 rounded-full bg-app-frame"/></div>
      <div className="space-y-2 px-2.5 pt-2 pb-2.5">
        {topic==='import'?<>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="flex items-center gap-1 text-sm font-extrabold"><Icon name="pin" size={16}/>景點收藏</span>
            <GuideTarget number={2}>匯入貼文</GuideTarget>
          </div>
          <div className="relative isolate overflow-hidden rounded-lg">
            <Photo place={seed[9]} className="h-20"/>
            <span className="absolute bottom-1.5 left-1.5 flex items-center gap-1 rounded-md bg-[#221b30] px-1.5 py-1 text-sm font-bold text-white"><SourceMark source="Threads"/>九份老街</span>
          </div>
          <div className="space-y-2 rounded-xl border border-app-line bg-app-surface p-2">
            <p className="text-sm font-extrabold">匯入社群貼文</p>
            <p className="rounded-md border border-app-line px-2 py-1 text-sm text-app-muted">貼文連結</p>
            <GuideTarget number={3}>加入待確認</GuideTarget>
          </div>
        </>:<>
          <p className="font-display text-lg font-extrabold">{headings[topic]}</p>
          {topic==='inbox'&&<>
            <div className="flex items-center gap-2 rounded-lg border border-app-line bg-app-surface p-2">
              <Photo place={seed[1]} className="size-10 shrink-0 rounded-md"/>
              <p className="min-w-0 text-sm font-bold">新竹老宅咖啡<span className="block font-medium text-app-muted">缺少地址</span></p>
            </div>
            <GuideTarget number={1}>補齊地點資訊</GuideTarget>
            <GuideTarget number={2} icon="pin">店名、地區、地址</GuideTarget>
            <GuideTarget number={3} icon="check">確認並加入收藏</GuideTarget>
          </>}
          {topic==='home'&&<>
            <GuideTarget number={1} icon="search">搜尋店名、地址</GuideTarget>
            <GuideTarget number={2} icon="grid">篩選與排序</GuideTarget>
            <div className="overflow-hidden rounded-xl border border-app-line bg-app-surface">
              <Photo place={seed[0]} className="h-19"/>
              <div className="flex items-center gap-2 p-2 text-sm font-extrabold"><GuideMarker number={3}/>東門城<Icon name="right" size={16}/></div>
            </div>
          </>}
          {topic==='map'&&<>
            <div className="relative isolate h-24 overflow-hidden rounded-xl">
              <MapArt/>
              <div className="absolute top-2 right-2 flex items-center gap-1 rounded-lg bg-app-surface px-1.5 py-1 text-app-action-dark shadow-sm"><GuideMarker number={1}/><Icon name="plus" size={16}/></div>
              <span className="absolute top-8 left-[40%]"><MapPin cat={2} selected/></span>
            </div>
            <p className="text-sm font-extrabold">探索收藏</p>
            <GuideTarget number={2}>不限地圖範圍</GuideTarget>
            <div className="flex items-center justify-between gap-1 text-sm font-bold"><span className="flex items-center gap-1"><Icon name="pin" size={16}/>東門城</span><GuideTarget number={3} icon="plus">加入</GuideTarget></div>
          </>}
          {topic==='route'&&<>
            <div className="relative isolate h-20 overflow-hidden rounded-xl"><MapArt route={[seed[0],seed[7]]} start={origin}/><span className="absolute top-2 left-2 rounded-md bg-app-surface px-2 py-1 text-sm font-bold">新竹散步</span></div>
            <GuideTarget number={1} icon="check">東門城、新竹公園</GuideTarget>
            <GuideTarget number={2} icon="route">規劃路線</GuideTarget>
            <GuideTarget number={3} icon="share">分享路線給朋友</GuideTarget>
          </>}
          {topic==='journal'&&<>
            <Photo place={seed[0]} className="h-18 rounded-xl"/>
            <div className="flex items-center gap-2 text-sm font-extrabold"><GuideMarker number={1}/>我的旅遊紀錄</div>
            <p className="rounded-lg border border-app-line bg-app-surface px-2 py-1.5 text-sm text-app-muted">下次來拍護城河的夕陽。</p>
            <GuideTarget number={2} icon="save">儲存筆記</GuideTarget>
            <GuideTarget number={3} icon="camera">加入照片</GuideTarget>
          </>}
        </>}
      </div>
      {topic!=='import'&&<div className="grid grid-cols-4 gap-0.5 border-t border-app-line bg-app-surface p-1.5">
        {tabs.map(([id,label,icon])=><span key={id} className={`grid justify-items-center gap-1 rounded-lg px-0.5 py-1 text-sm font-bold ${id===activeTab?'bg-app-tint text-app-action-dark':'text-app-muted'}`}><Icon name={icon} size={15}/>{label}</span>)}
      </div>}
    </div>
    <figcaption className="mt-2.5 text-center text-sm font-medium text-app-muted">畫面示意・數字對照下方步驟</figcaption>
  </figure>
}

function AppGuide({activate}:{activate:(id:GuideTopic)=>void}) {
  const [topic,setTopic]=useState<GuideTopic>()
  const title=useRef<HTMLHeadingElement>(null)
  const topicButtons=useRef<Partial<Record<GuideTopic,HTMLButtonElement>>>({})
  const returnTo=useRef<GuideTopic>(undefined)
  const current=guideTopics.find(item=>item.id===topic)
  useEffect(()=>{
    if(topic){
      title.current?.focus({preventScroll:true})
      title.current?.closest('dialog')?.scrollTo(0,0)
    }else if(returnTo.current){
      topicButtons.current[returnTo.current]?.focus()
      returnTo.current=undefined
    }
  },[topic])
  function back(id:GuideTopic) {
    returnTo.current=id
    setTopic(undefined)
  }

  return <div className="bg-app-canvas p-4">
    <header className="mb-4">
      {current?<button type="button" className="inline-flex min-h-11 items-center gap-1.5 rounded-xl pr-3 text-sm font-bold text-app-action-dark hover:underline" onClick={()=>back(current.id)}><Icon name="back" size={17}/>所有主題</button>:
        <p className="mb-2 flex min-h-9 items-center gap-2 pr-12 text-sm font-extrabold text-app-action-dark"><Icon name="help" size={18}/>使用指南</p>}
      <h2 id="dialog-title" ref={title} tabIndex={-1} className="pr-10 font-display text-[clamp(1.5rem,7.5vw,1.875rem)] leading-tight font-extrabold">{current?.title??'你想做什麼？'}</h2>
      {!current&&<p className="mt-1.5 text-sm leading-relaxed text-app-muted">選一個主題，對照畫面看怎麼操作。</p>}
    </header>
    {current?<div className="space-y-4">
      <div>
        <p className="mb-2 text-sm font-bold text-app-muted">入口：<strong className="text-app-action-dark">{current.entry}</strong></p>
        <GuideScene key={current.id} topic={current.id}/>
      </div>
      <ol className="divide-y divide-app-line rounded-2xl border border-app-line bg-app-surface px-3.5" aria-label="操作步驟">
        {current.steps.map(([label,description],i)=><li key={label} className="flex items-start gap-3 py-3">
          <GuideMarker number={i+1}/>
          <div><h3 className="text-sm leading-7 font-extrabold">{label}</h3><p className="text-sm leading-relaxed text-app-muted">{description}</p></div>
        </li>)}
      </ol>
      {'tip' in current&&<p className="rounded-xl bg-app-tint px-3 py-2.5 text-sm leading-relaxed text-app-muted"><strong className="text-app-action-dark">提醒：</strong>{current.tip}</p>}
      <PrimaryButton className="w-full" onClick={()=>activate(current.id)}>{current.action}<Icon name="right" size={18}/></PrimaryButton>
      {current.id==='import'&&<button type="button" className={`${subtle} w-full`} onClick={()=>setTopic('inbox')}>已匯入？看怎麼確認地點<Icon name="right" size={16}/></button>}
    </div>:<>
      <div aria-hidden="true" className="relative isolate mb-3 overflow-hidden rounded-2xl bg-app-accent">
        <Photo place={seed[9]} className="h-32"/>
        <div className="absolute inset-0 bg-gradient-to-t from-[#23172e] via-transparent to-transparent"/>
        <span className="absolute bottom-2.5 left-3 flex items-center gap-1.5 rounded-lg bg-[#23172e] px-2 py-1 text-sm font-bold text-white"><Icon name="pin" size={16}/>九份老街</span>
      </div>
      <ul className="grid gap-2">{guideTopics.map(item=><li key={item.id}>
      <button type="button" ref={el=>{if(el)topicButtons.current[item.id]=el}} onClick={()=>setTopic(item.id)} className="flex min-h-15 w-full items-center gap-3 rounded-xl border border-app-line bg-app-surface px-3 py-2 text-left hover:border-app-action hover:bg-app-tint">
        <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-app-tint text-app-action-dark"><Icon name={item.icon} size={19}/></span>
        <span className="min-w-0 flex-1"><strong className="block text-base leading-tight font-extrabold">{item.title}</strong><span className="mt-0.5 block text-sm leading-snug text-app-muted">{item.summary}</span></span>
        <span className="shrink-0 text-app-action-dark"><Icon name="right" size={17}/></span>
      </button>
      </li>)}</ul>
    </>}
  </div>
}

function RouteShare({trip,text}:{trip:Trip;text:string}) {
  const preview=useRef<HTMLTextAreaElement>(null)
  const [feedback,setFeedback]=useState('')
  async function send() {
    try {await navigator.share({title:trip.name||'景點收藏 · 行程',text});setFeedback('已送出分享內容。')}
    catch(error){if(!(error instanceof DOMException&&error.name==='AbortError'))setFeedback('無法開啟分享，請改用「複製行程」。')}
  }
  async function copy() {
    try {await navigator.clipboard.writeText(text);setFeedback('已複製，可貼到 LINE 或訊息。')}
    catch {preview.current?.focus();preview.current?.select();setFeedback('已選取行程文字，請手動複製。')}
  }
  return <div className="space-y-3">
    <h2 id="dialog-title" className="pr-11 font-display text-2xl font-extrabold">分享路線</h2>
    <p className="text-sm text-app-muted">朋友會收到站點順序與可開啟的地圖連結，不需要安裝 App。</p>
    <label className="block text-sm font-bold">分享預覽<textarea ref={preview} readOnly value={text} rows={7} className={`${field} mt-1 resize-y whitespace-pre-wrap bg-app-canvas font-medium`}/></label>
    <div className="flex flex-wrap gap-2">{typeof navigator.share==='function'&&<PrimaryButton onClick={send}><Icon name="share" size={17}/>系統分享</PrimaryButton>}<button type="button" className={subtle} onClick={copy}>複製行程</button></div>
    <p role="status" className="text-sm text-app-action-dark">{feedback}</p>
  </div>
}

const catalogKey = 'travel-place-catalog-v1'

export default function App() {
  const [tab,setTab]=useState<Tab>('home')
  const [places,setPlaces]=useState(()=>[seed[0],demoBranches[0],...seed.slice(1)])
  const [pending,setPending]=useState(pendingSeed)
  const [cat,setCat]=useState(-1)
  const [homeSort,setHomeSort]=useState<PlaceSort>('oldest')
  const [planCat,setPlanCat]=useState(-1)
  const [planSort,setPlanSort]=useState<PlaceSort>('newest')
  const [planQuery,setPlanQuery]=useState('')
  const [query,setQuery]=useState('')
  const [active,setActive]=useState<number>()
  const [source,setSource]=useState<typeof sources[number]>('全部')
  const [city,setCity]=useState('')
  const [district,setDistrict]=useState('')
  const [camera,setCamera]=useState<Camera>(fullTaiwan)
  const [mapScope,setMapScope]=useState<'viewport'|'all'>('viewport')
  const [detail,setDetail]=useState<Place>()
  const [editing,setEditing]=useState<Place>()
  const [selected,setSelected]=useState<number[]>([])
  const [startOption,setStartOption]=useState('location')
  const [endOption,setEndOption]=useState('auto')
  const [geo,setGeo]=useState<Point>()
  const [result,setResult]=useState<Trip>()
  const [trips,setTrips]=useState<Trip[]>([])
  const [history,setHistory]=useState<Trip[]>([])
  const [routeView,setRouteView]=useState<RouteSection|'result'>('plan')
  const [routeBack,setRouteBack]=useState<RouteSection>('plan')
  const [modal,setModal]=useState<'share'|'shared'|'trip'|'guide'|'route-share'|'appearance'>()
  const [importedId,setImportedId]=useState<number>()
  const [notice,setNotice]=useState('')
  const [showStyle,setShowStyle]=useState(false)
  const [appearance,setAppearance]=useState<Appearance>('light')
  const [typeface,setTypeface]=useState<Typeface>('jakarta')
  const [drag,setDrag]=useState<number>()
  const main=useRef<HTMLElement>(null)
  const mapRegion=useRef<HTMLElement>(null)
  const shareRef=useRef<HTMLInputElement>(null)
  const guideTrigger=useRef<HTMLButtonElement>(null)
  useEffect(()=>{
    try {
      const raw=localStorage.getItem(catalogKey)
      if(!raw)return
      const saved=JSON.parse(raw) as { places?:Place[]; pending?:Place[] }
      if(Array.isArray(saved.places)&&Array.isArray(saved.pending)){setPlaces(saved.places);setPending(saved.pending)}
    } catch { setNotice('無法讀取此瀏覽器的收藏。') }
  },[])
  useEffect(()=>{if(!notice)return;const timer=window.setTimeout(()=>setNotice(''),3600);return ()=>window.clearTimeout(timer)},[notice])
  function saveCatalog(nextPlaces:Place[],nextPending:Place[]) {
    try {
      localStorage.setItem(catalogKey,JSON.stringify({places:nextPlaces,pending:nextPending}))
      setPlaces(nextPlaces);setPending(nextPending)
      return true
    } catch {
      setNotice('無法儲存景點，請檢查瀏覽器的儲存空間或權限。')
      return false
    }
  }
  function resetScroll() {main.current?.scrollTo(0,0);main.current?.focus({preventScroll:true})}
  function navigate(target:Tab) {setShowStyle(false);setTab(target);setDetail(undefined);setEditing(undefined);resetScroll()}
  function open(p:Place) {setDetail(p);resetScroll()}
  function openGuideTopic(topic:GuideTopic) {
    if(topic==='import'){setModal('share');return}
    setModal(undefined)
    if(topic==='route')setRouteView('plan')
    if(topic==='journal'){
      navigate('home')
      open(places.find(place=>place.id===seed[0].id) ?? seed[0])
    }else navigate(topic)
    requestAnimationFrame(resetScroll)
  }
  const cities=[...new Set(places.map(cityOf))].sort((a,b)=>a.localeCompare(b,'zh-TW'))
  const districts=city?[...new Set(places.filter(p=>cityOf(p)===city).map(districtOf).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'zh-TW')):[]
  function changeDistrict(value:string) {setDistrict(value);setCamera(fullTaiwan);setActive(undefined)}
  function changeCity(value:string) {setCity(value);changeDistrict('')}
  function clearFilters() {changeCity('');setSource('全部');setCat(-1);setQuery('')}
  const homeChips=[
    ...(city?[{label:[city,district].filter(Boolean).join('・'),clear:()=>district?changeDistrict(''):changeCity('')}]:[]),
    ...(cat!==-1?[{label:categories[cat][0],clear:()=>setCat(-1)}]:[]),
    ...(source!=='全部'?[{label:source,clear:()=>setSource('全部')}]:[]),
    ...(homeSort!=='oldest'?[{label:sortOptions.find(([key])=>key===homeSort)![1],clear:()=>setHomeSort('oldest')}]:[]),
  ]
  const locationFilters=<div role="group" aria-label="地區篩選" className="mb-3 flex flex-wrap gap-2">
    <select aria-label="依縣市篩選收藏" className={`${field} min-w-0 flex-1 basis-32 font-bold`} value={city} onChange={e=>changeCity(e.target.value)}><option value="">所有縣市</option>{cities.map(name=><option key={name} value={name}>{name}</option>)}</select>
    {city&&districts.length>0&&<select aria-label={`依${city}行政區篩選收藏`} className={`${field} min-w-0 flex-1 basis-32 font-bold`} value={district} onChange={e=>changeDistrict(e.target.value)}><option value="">全縣市</option>{districts.map(name=><option key={name} value={name}>{name}</option>)}</select>}
  </div>
  const filtered=places.filter(p=>(!city||cityOf(p)===city)&&(!district||districtOf(p)===district)&&(cat===-1||p.cat===cat)&&(source==='全部'||p.source===source)&&[p.name,p.address,p.area,p.text].some(s=>normalizeSearch(s).includes(normalizeSearch(query.trim()))))
  const planPlaces=sortPlaces(places.filter(p=>(planCat===-1||p.cat===planCat)&&[p.name,p.area,p.address].some(s=>normalizeSearch(s).includes(normalizeSearch(planQuery.trim())))),planSort)
  const chosenPlaces=selected.map(id=>places.find(p=>p.id===id)).filter((p):p is Place=>!!p)
  const intermediatePlaces=chosenPlaces.filter(p=>`${p.id}`!==startOption&&`${p.id}`!==endOption)
  const canPlan=intermediatePlaces.length>0||(endOption!=='auto'&&endOption!=='return'&&endOption!==startOption)
  const mappedPlaces=filtered.filter(inTaiwan)
  const visiblePlaces=mappedPlaces.filter(p=>withinCamera(worldPoint(p),camera))
  const current=visiblePlaces.find(p=>p.id===active)
  const mapList=sortPlaces(mapScope==='viewport'?visiblePlaces:mappedPlaces,'name')
  function focusMapPlace(p:Place) {
    const {x,y}=worldPoint(p)
    const zoom=Math.max(camera.zoom,4)
    const edge=.5/zoom
    setCamera({zoom,x:clamp(x,edge,1-edge),y:clamp(y,edge,1-edge)})
    setActive(p.id)
    mapRegion.current?.focus({preventScroll:true})
    mapRegion.current?.scrollIntoView({block:'nearest'})
  }
  const detailSaved=!!detail&&places.some(p=>p.id===detail.id)
  function saveBranch(branch:Place) {
    if(saveCatalog(places.some(p=>p.id===branch.id)?places:[...places,branch],pending)){
      setNotice(`已收藏：${branch.branchName}`)
    }
  }
  function openTrip(trip:Trip,back:RouteSection) {
    setResult(trip);setRouteBack(back);setRouteView('result');resetScroll()
  }
  function add(p:Place) {
    if(selected.includes(p.id)) {setNotice('這個地點已在路線中');return}
    if(selected.length>=8){setNotice('每條路線最多可選 8 個地點');return}
    setSelected([...selected,p.id]);setRouteView('plan');setNotice(`已加入路線：${p.name}`)
  }
  function plan() {
    if(!canPlan)return
    const start=places.find(p=>`${p.id}`===startOption) || geo || origin
    const end=endOption==='return'?start:places.find(p=>`${p.id}`===endOption)
    const stops=optimize(intermediatePlaces,start,end)
    const createdAt=Date.now()
    const trip={id:createdAt,name:'',folder:'',stops,start,end,createdAt}
    setHistory(previous=>[trip,...previous]);openTrip(trip,'plan')
  }
  function move(from:number,to:number) {
    if(!result||to<0||to>=result.stops.length||to===from)return
    const stops=[...result.stops];const [p]=stops.splice(from,1);stops.splice(to,0,p)
    setResult({...result,stops})
    setHistory(previous=>previous.map(t=>t.id===result.id?{...t,stops}:t))
    setTrips(previous=>previous.map(t=>t.id===result.id?{...t,stops}:t))
  }
  function share(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const link=new URL(shareRef.current?.value||'https://instagram.com')
    const valid=/^(www\.)?(instagram\.com|threads\.net|threads\.com)$/i.test(link.hostname)&&/^https?:$/.test(link.protocol)
    if(!valid){shareRef.current?.setCustomValidity('請貼上 Instagram 或 Threads 的貼文連結');shareRef.current?.reportValidity();return}
    const id=Date.now()
    const item:Place={...seed[0],id,name:'新貼文（店名待確認）',cat:5,source:link.hostname.includes('instagram')?'Instagram':'Threads',photo:undefined,area:'',address:'',time:'',text:link.href}
    if(saveCatalog(places,[item,...pending])){setImportedId(id);setModal('shared')}
  }
  function confirmImported() {
    const item=pending.find(p=>p.id===importedId)
    setModal(undefined);navigate('inbox');setEditing(item)
  }
  const draftStart=places.find(p=>`${p.id}`===startOption)?.name||(geo?'目前位置':'新竹車站')
  const draftEnd=endOption==='auto'?'最後一站':endOption==='return'?'回到起點':places.find(p=>`${p.id}`===endOption)?.name||'指定終點'
  const total=result?[...result.stops,...(result.end?[result.end]:[])].reduce((sum,p,i)=>sum+distance(i>0?result.stops[i-1]:result.start,p),0):0
  const tripStart=result?.start
  const tripEnd=result?.end
  const startPlace=places.find(p=>p===tripStart)
  const endPlace=places.find(p=>p===tripEnd)
  const startLabel=startPlace?.name||(tripStart===origin?'新竹車站':'目前位置')
  const endLabel=tripEnd?(tripEnd===tripStart?`返回${startLabel}`:endPlace?.name||'指定終點'):result?.stops.at(-1)?.name||startLabel
  const shareText=result?[
    result.name||'景點收藏 · 我的行程',
    `起點：${startLabel}${startPlace?`\n${queryMaps(startPlace)}`:''}`,
    ...result.stops.map((p,i)=>`${i+1}. ${p.name}｜${p.address}\n${queryMaps(p)}`),
    `終點：${endLabel}${endPlace&&tripEnd!==tripStart?`\n${queryMaps(endPlace)}`:''}`,
    `約 ${total.toFixed(1)} 公里（直線估算）`,
  ].join('\n\n'):''
  const heading=detail?detail.name:editing?(editing.brandId?'選擇分店':'修正地點'):tab==='map'?'收藏地圖':tab==='home'?'我的收藏':tab==='inbox'?'待確認':routeView==='result'?'路線結果':'行程規劃'
  return <div data-appearance={appearance} data-typeface={typeface} className="h-dvh overflow-auto bg-[radial-gradient(ellipse_at_top,var(--color-app-canvas),var(--color-app-accent))] font-app text-app-ink">
   <div className="flex min-h-full flex-col items-center justify-center gap-3 min-[425px]:p-4">
    <div className="hidden w-full max-w-[393px] items-center justify-between gap-2 min-[425px]:flex"><span className="text-sm font-bold text-app-accent-ink">iPhone 16 · 原型預覽</span><button type="button" aria-pressed={showStyle} onClick={()=>{setShowStyle(!showStyle);resetScroll()}} className={subtle}>{showStyle?'返回 App 預覽':'Style · 設計規範'}</button></div>
    <div className="relative isolate flex h-dvh w-full max-w-[393px] shrink-0 flex-col overflow-hidden bg-app-canvas min-[425px]:h-[min(852px,calc(100dvh-88px))] min-[425px]:rounded-[48px] min-[425px]:shadow-[0_0_0_5px_var(--color-app-frame),0_0_0_6px_var(--color-app-wisteria-gray),0_24px_60px_#34325540]">
    <div aria-hidden="true" className="relative hidden h-11 shrink-0 items-center justify-between bg-app-surface min-[425px]:flex px-7 text-[15px] font-extrabold text-app-ink">
      <span className="tabular-nums">9:41</span>
      <span className="absolute top-2 left-1/2 h-6 w-[104px] -translate-x-1/2 rounded-full bg-[#101620]"/>
      <svg width="61" height="16" viewBox="0 0 61 16" fill="currentColor"><path d="M1 10h2v4H1zm4-2h2v6H5zm4-3h2v9H9zm4-3h2v12h-2z"/><path d="M21 5a11 11 0 0 1 15 0l-1.5 1.5a9 9 0 0 0-12 0zm3 3a7 7 0 0 1 9 0l-1.5 1.5a5 5 0 0 0-6 0zm2.8 3a2.7 2.7 0 0 1 3.4 0l-1.7 2z"/><rect x="41" y="4" width="17" height="9" rx="2.3" fill="none" stroke="currentColor"/><rect x="43" y="6" width="13" height="5" rx="1"/><path d="M59 7h1v3h-1z"/></svg>
    </div>
    <header className="shrink-0 border-b border-app-line bg-app-surface"><div className="flex h-[62px] items-center justify-between gap-2 px-4">
      <button onClick={()=>navigate('home')} className="flex min-h-11 items-center gap-2.5 text-left"><span className="grid size-10 shrink-0 place-items-center rounded-[13px] bg-app-brand text-white shadow-md shadow-app-brand/30"><Icon name="pin" size={23}/></span><span className="text-lg leading-tight font-extrabold tracking-tight">景點收藏</span></button>
      {!showStyle&&<div className="flex shrink-0 items-center gap-2"><PrimaryButton className="max-[360px]:px-2" onClick={()=>setModal('share')}><Icon name="plus" size={18}/>匯入貼文</PrimaryButton><button type="button" className={`${subtle} size-11 px-0`} aria-label="外觀設定" aria-haspopup="dialog" onClick={()=>setModal('appearance')}><Icon name={appearance==='light'?'sun':'moon'} size={20}/></button></div>}
    </div></header>

    <main ref={main} tabIndex={-1} className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto px-4 pt-4 pb-5 [scrollbar-width:thin] focus:outline-none">
      {showStyle ? <StyleGuide appearance={appearance} typeface={typeface} setAppearance={setAppearance} setTypeface={setTypeface} openExample={()=>{navigate('home');open(seed[0])}} tryButton={()=>setNotice('這是主要按鈕的互動示範')}/> : <>
      {(detail||editing)&&<button onClick={()=>{setDetail(undefined);setEditing(undefined);resetScroll()}} className={`${subtle} mb-3`}><Icon name="back" size={16}/>返回{editing?'待確認':tabs.find(t=>t[0]===tab)?.[1]}</button>}
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0 flex-1"><div className="mb-1 flex items-center gap-1.5 text-app-caption font-bold text-app-action-dark"><span className="size-2 rounded-full bg-app-brand"/>{detail?detail.area:tab==='map'?'台灣 · 收藏總覽':'景點收藏'}</div><PageTitle>{heading}</PageTitle>{!detail&&!editing&&<p className="mt-1.5 text-app-caption text-app-muted">{tab==='map'?'移動地圖找同一帶的收藏，直接挑幾站排進行程。':tab==='home'?'把社群上想去的店家和景點，收在同一個地方。':tab==='inbox'?'確認貼文裡的店名和位置，再加入收藏。':routeView==='result'?'依直線距離排列，實際步行路線以 Google Maps 為準。':'規劃下一趟行程，也能回看以前排好的路線。'}</p>}</div>
        <button ref={guideTrigger} type="button" aria-label="開啟使用指南" aria-haspopup="dialog" className={`${subtle} size-11 shrink-0 self-start px-0`} onClick={()=>setModal('guide')}><Icon name="help" size={23}/></button>
      </div>

      {!detail&&!editing&&(tab==='map'||tab==='home')&&<>
        <div className="relative mb-3 flex items-center rounded-xl border border-app-line bg-app-surface shadow-sm"><span className="pointer-events-none absolute left-3.5 text-app-muted"><Icon name="search" size={19}/></span><input type="search" aria-label="搜尋店名、地址或貼文內容" placeholder="搜尋店名、地址或貼文內容" value={query} onChange={e=>setQuery(e.target.value)} className="min-h-12 w-full rounded-xl pl-11 pr-3 text-sm placeholder:text-app-muted"/></div>
        {tab==='home'&&<>
          {locationFilters}
          <details className={`${panel} group overflow-hidden`}>
            <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-2 px-3 text-sm font-bold text-app-action-dark [&::-webkit-details-marker]:hidden"><span className="flex items-center gap-2"><Icon name="grid" size={16}/>篩選與排序</span><span className="transition-transform group-open:rotate-180"><Icon name="down" size={16}/></span></summary>
            <div className="grid gap-3 border-t border-app-line p-3">
              <div role="group" aria-label="依貼文來源篩選" className="grid grid-cols-3 gap-1 rounded-xl bg-app-tint p-1">
                {sources.map(item=><button key={item} aria-pressed={source===item} onClick={()=>setSource(item)} className={`flex min-h-11 items-center justify-center gap-1 rounded-lg px-1 text-sm font-bold ${source===item?'bg-app-surface text-app-action-dark shadow-sm':'text-app-muted hover:bg-app-surface/60'}`}>{item==='全部'?null:<SourceMark source={item}/>} {item}</button>)}
              </div>
              <Filters value={cat} onChange={setCat}/>
              <label className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3 text-sm font-bold">排序<SortSelect label="收藏清單排序" value={homeSort} onChange={setHomeSort}/></label>
            </div>
          </details>
          {homeChips.length>0&&<div role="group" aria-label="已套用條件" className="mt-2 flex flex-wrap gap-1.5">{homeChips.map(({label,clear})=><button key={label} type="button" onClick={clear} aria-label={`清除${label}`} className="inline-flex min-h-11 items-center gap-1 rounded-full bg-app-tint px-3 text-sm font-bold text-app-action-dark">{label}<Icon name="close" size={14}/></button>)}</div>}
          <section className="mt-4" aria-label="收藏景點">
            <div className="mb-3 flex items-center gap-2"><h2 className="text-lg font-extrabold">收藏清單</h2><span className={countBadge} aria-live="polite">{filtered.length} 個地點</span></div>
            {filtered.length?<div className="grid gap-2.5">{sortPlaces(filtered,homeSort).map(p=><PlaceCard key={p.id} p={p} compact open={()=>open(p)}/>)}</div>:<div className={`${panel} space-y-2 p-4 text-sm`}><p>找不到符合條件的收藏景點。</p><button type="button" className={subtle} onClick={clearFilters}>清除篩選</button></div>}
          </section>
        </>}
        {tab==='map'&&<>
          {locationFilters}
          <section ref={mapRegion} tabIndex={-1} className={`${panel} overflow-hidden`} aria-label="台灣收藏地圖">
            <ExplorerMap places={mappedPlaces} active={current?.id} onPick={p=>setActive(p.id)} camera={camera} onCamera={setCamera}/>
            <div className="flex items-center justify-between gap-2 border-t border-app-line px-3 py-1.5">
              <span className={countBadge}>畫面內 {visiblePlaces.length}／{mappedPlaces.length} 個</span>
              <button type="button" disabled={camera.zoom===1} onClick={()=>{setCamera(fullTaiwan);setActive(undefined)}} className="flex min-h-11 items-center gap-1 text-sm font-bold text-app-action-dark disabled:text-app-muted/60"><Icon name="locate" size={17}/>回到台灣總覽</button>
            </div>
          </section>
          <p id="map-gesture-help" className="sr-only">放大後可拖曳平移。雙指縮放、雙擊放大，或使用 ＋／−；桌面也可用滾輪及方向鍵。</p>
          {(city||source!=='全部'||cat!==-1||query)&&<div className="mt-2 flex flex-wrap items-center justify-between gap-x-2"><span className="text-app-caption text-app-muted">目前篩選：{[city,district,source!=='全部'?source:'',cat!==-1?categories[cat][0]:'',query?'搜尋關鍵字':''].filter(Boolean).join(' · ')}</span><button type="button" onClick={clearFilters} className="min-h-11 text-sm font-bold text-app-action-dark">清除篩選</button></div>}
          {current&&<div className="mt-3 grid gap-2"><PlaceCard p={current} compact open={()=>open(current)}/><PrimaryButton onClick={()=>add(current)} disabled={selected.includes(current.id)}><Icon name={selected.includes(current.id)?'check':'plus'} size={17}/>{selected.includes(current.id)?'已加入路線':'加入路線'}</PrimaryButton></div>}
          <section className={`${panel} mt-3 space-y-2 p-3`} aria-labelledby="map-list-title">
            <div className="flex flex-wrap items-center justify-between gap-2"><h2 id="map-list-title" className="text-lg font-extrabold">探索收藏</h2><span className={countBadge} aria-live="polite">{mapList.length} 個景點</span></div>
            <div role="group" aria-label="地圖清單範圍" className="grid grid-cols-2 gap-1 rounded-xl bg-app-tint p-1">{([['viewport','目前地圖範圍'],['all','不限地圖範圍']] as const).map(([scope,label])=><button type="button" key={scope} aria-pressed={mapScope===scope} onClick={()=>setMapScope(scope)} className={`min-h-11 rounded-lg px-1 text-sm font-bold ${mapScope===scope?'bg-app-surface text-app-action-dark shadow-sm':'text-app-muted hover:bg-app-surface'}`}>{label}</button>)}</div>
            {selected.length>0&&<button type="button" onClick={()=>{setRouteView('plan');navigate('route')}} className="flex min-h-11 w-full items-center justify-between gap-2 rounded-xl bg-app-tint px-3 text-left text-sm font-bold text-app-action-dark"><span>已選 {selected.length} 個景點 · 前往 Plan</span><Icon name="right" size={17}/></button>}
            {mapList.length>0?<ul className="divide-y divide-app-line">{mapList.map(p=>{
              const inPlan=selected.includes(p.id)
              return <li key={p.id} className="flex min-h-14 items-center gap-1 py-1">
                <button type="button" className="flex min-h-11 min-w-0 flex-1 items-center gap-2 rounded-lg pr-1 text-left hover:bg-app-tint" onClick={()=>open(p)}><Landmark cat={p.cat} size={26}/><span className="min-w-0"><span className="block text-sm font-extrabold">{p.name}</span><span className="block text-sm text-app-muted">{p.area}</span></span></button>
                <button type="button" aria-label={`在地圖上查看${p.name}`} title="在地圖上查看" className={`${subtle} size-11 shrink-0 px-0`} onClick={()=>focusMapPlace(p)}><Icon name="locate" size={17}/></button>
                <button type="button" aria-label={inPlan?`${p.name}已加入路線`:`將${p.name}加入路線`} disabled={inPlan} onClick={()=>add(p)} className="inline-flex min-h-11 shrink-0 items-center gap-1 rounded-xl bg-app-tint px-2 text-sm font-bold text-app-action-dark"><Icon name={inPlan?'check':'plus'} size={15}/>{inPlan?'已加入':'加入'}</button>
              </li>
            })}</ul>:<p className="rounded-xl bg-app-tint p-3 text-sm text-app-muted">{mappedPlaces.length?'這個範圍沒有收藏。試著縮小地圖，或切換「不限地圖範圍」。':'沒有符合條件的收藏，可以清除篩選再試。'}</p>}
          </section>
        </>}
      </>}

      {detail&&<div className="grid items-start gap-4">
        <section className={`${panel} overflow-hidden`}><Photo key={detail.id} place={detail} className={detail.brandId?'h-32':'h-55'}/><div className="space-y-3 p-4"><div className="flex flex-wrap gap-2"><Badge cat={detail.cat}/>{detail.brandId&&<span className={countBadge}>示範分店 · {detailSaved?'已收藏':'未收藏'}</span>}</div><p className="flex items-center gap-2 text-sm"><Icon name="pin" size={17}/>{detail.address}</p><p className="flex items-center gap-2 text-sm"><Icon name="clock" size={17}/>{detail.time||'營業時間待確認'}</p><h2 className="flex items-center gap-2 text-lg font-extrabold"><SourceMark source={detail.source}/>原始貼文 · {detail.source}</h2>{/^https?:\/\//.test(detail.text)?<a href={detail.text} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center text-sm font-bold text-app-action-dark">開啟原始貼文</a>:<p className="text-sm leading-relaxed text-app-muted">{detail.text}</p>}{detail.brandId&&<div className="flex flex-wrap gap-2">{detailSaved?<PrimaryButton onClick={()=>add(detail)}><Icon name={selected.includes(detail.id)?'check':'plus'} size={17}/>{selected.includes(detail.id)?'已加入路線':'加入路線'}</PrimaryButton>:<PrimaryButton onClick={()=>saveBranch(detail)}><Icon name="save" size={17}/>收藏這家分店</PrimaryButton>}</div>}</div></section>
        <PlaceJournal key={detail.id} placeId={detail.id} placeName={detail.name}/>
        <OtherBranches place={detail} places={places} open={open}/>
        <section className={`${panel} overflow-hidden`}><MapView key={detail.id} places={[detail]} active={detail.id} compact/>{!detail.brandId&&<div className="flex flex-wrap gap-2 p-4"><PrimaryButton onClick={()=>add(detail)}><Icon name={selected.includes(detail.id)?'check':'plus'} size={17}/>{selected.includes(detail.id)?'已加入路線':'加入路線'}</PrimaryButton><a href={queryMaps(detail)} target="_blank" rel="noreferrer" className={subtle}><Icon name="arrow" size={16}/>在 Google Maps 開啟</a></div>}</section>
      </div>}

      {!detail&&!editing&&tab==='route'&&<div role="group" aria-label="路線功能" className="mb-4 grid grid-cols-3 gap-1 rounded-2xl bg-app-tint p-1">
        {routeSections.map(([id,label])=><button key={id} aria-pressed={(routeView==='result'?routeBack:routeView)===id} onClick={()=>{setRouteView(id);resetScroll()}} className={`min-h-11 rounded-xl px-1 text-sm font-bold ${(routeView==='result'?routeBack:routeView)===id?'bg-app-surface text-app-action-dark shadow-sm':'text-app-muted hover:bg-app-surface/60'}`}>{label}</button>)}
      </div>}

      {!detail&&!editing&&tab==='route'&&routeView==='plan'&&<div className="grid min-w-0 grid-cols-1 items-start gap-4">
        <section className={`${panel} min-w-0 space-y-3 p-4`}>
          <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-lg font-extrabold">選擇想去的景點</h2><span className={countBadge}>已選 {selected.length}／8</span></div>
          {chosenPlaces.length>0&&<ul aria-label="已選景點" className="flex flex-wrap gap-1.5">{chosenPlaces.map(p=><li key={p.id}><button type="button" aria-label={`移除${p.name}`} onClick={()=>setSelected(previous=>previous.filter(id=>id!==p.id))} className="flex min-h-11 items-center gap-1.5 rounded-full bg-app-tint px-3 text-left text-sm font-bold text-app-action-dark">{p.name}<Icon name="close" size={14}/></button></li>)}</ul>}
          <input type="search" aria-label="搜尋行程景點" placeholder="搜尋名稱、地區或地址" className={field} value={planQuery} onChange={e=>setPlanQuery(e.target.value)}/>
          <div className="grid grid-cols-2 gap-2">
            <select aria-label="行程景點分類" value={planCat} className={`${field} min-w-0 font-bold`} onChange={e=>setPlanCat(Number(e.target.value))}><option value={-1}>所有分類</option>{categories.map(([name],i)=><option key={name} value={i}>{name}</option>)}</select>
            <SortSelect label="行程景點排序" value={planSort} onChange={setPlanSort}/>
          </div>
          <details className="group rounded-xl border border-app-line bg-app-canvas">
            <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 px-3 py-2 text-sm [&::-webkit-details-marker]:hidden">
              <span className="min-w-0"><span className="block font-bold">調整起點與終點</span><span className="block break-words text-app-muted">{draftStart} → {draftEnd}</span></span><span className="transition-transform group-open:rotate-180"><Icon name="down" size={16}/></span>
            </summary>
            <div className="space-y-3 border-t border-app-line p-3">
              <label className="block space-y-1 text-sm font-bold"><span className="flex items-center gap-2"><span className="size-2.5 rounded-full bg-app-start"/>起點</span><select className={field} value={startOption} onChange={e=>setStartOption(e.target.value)}><option value="location">{geo?'目前位置':'新竹車站（預設起點）'}</option>{places.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
              {startOption==='location'&&<button type="button" className={subtle} onClick={()=>{if(!navigator.geolocation){setNotice('無法定位，將使用新竹車站');return}navigator.geolocation.getCurrentPosition(pos=>{setGeo({...origin,lat:pos.coords.latitude,lng:pos.coords.longitude});setNotice('已使用目前位置')},()=>setNotice('無法定位，將使用新竹車站'),{timeout:6000})}}><Icon name="locate" size={17}/>取得目前位置</button>}
              <label className="block space-y-1 text-sm font-bold"><span className="flex items-center gap-2"><span className="size-2.5 rounded-full bg-app-end"/>終點</span><select className={field} value={endOption} onChange={e=>setEndOption(e.target.value)}><option value="auto">自動（最後一站）</option><option value="return">回到起點</option>{places.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
            </div>
          </details>
          <p className="text-sm text-app-muted" aria-live="polite">{planPlaces.length} 個符合條件的景點</p>
          {planPlaces.length>0?<div className="divide-y divide-app-line">{planPlaces.map(p=><label key={p.id} className="flex min-h-13 cursor-pointer items-center gap-2 rounded-lg py-2 text-sm hover:bg-app-tint"><input type="checkbox" className="size-5 shrink-0 accent-app-brand" checked={selected.includes(p.id)} onChange={e=>e.target.checked?add(p):setSelected(previous=>previous.filter(id=>id!==p.id))}/><span className="min-w-0 flex-1"><span className="block font-bold">{p.name}</span><span className="block text-app-muted">{p.area}</span></span><Badge cat={p.cat}/></label>)}</div>:<p className="rounded-xl bg-app-tint p-3 text-sm">沒有符合條件的景點，試試其他關鍵字或分類。</p>}
        </section>
      </div>}
      {!detail&&!editing&&tab==='route'&&routeView==='result'&&result&&<div className="grid items-start gap-4">
        <section className={`${panel} space-y-3 p-4`}>
          <h2 className="font-display text-xl font-extrabold">{result.name||'行程總覽'}</h2>
          <div className="grid grid-cols-2 gap-2 text-sm"><p className="rounded-xl bg-app-tint p-2.5"><span className="block text-app-muted">起點</span><strong>{startLabel}</strong></p><p className="rounded-xl bg-app-tint p-2.5"><span className="block text-app-muted">終點</span><strong>{endLabel}</strong></p></div>
          <p className="text-sm text-app-muted">{result.stops.length} 個已排景點 · 約 {total.toFixed(1)} 公里（直線）</p>
        </section>
        <section className={`${panel} space-y-3 p-4`}><h2 className="text-lg font-extrabold">行程順序</h2><p className="text-sm text-app-muted">可拖曳排序，也可以用上下按鈕調整。</p>
          {result.stops.map((p,i)=><div key={p.id} draggable onDragStart={e=>{e.dataTransfer.setData('text/plain',String(i));setDrag(i)}} onDragEnd={()=>setDrag(undefined)} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(drag!==undefined)move(drag,i);setDrag(undefined)}} className="flex flex-wrap items-center gap-2 rounded-xl border border-app-line p-2"><span className="grid size-7 place-items-center rounded-full bg-app-action text-sm font-bold text-white">{i+1}</span><div className="min-w-24 flex-1 text-sm"><p className="font-bold">{p.name}</p><p className="text-app-muted">{distance(result.stops[i-1]||result.start,p).toFixed(1)} 公里</p></div><button onClick={()=>move(i,i-1)} disabled={!i} aria-label={`上移${p.name}`} className={`${subtle} size-11 px-0 disabled:opacity-50`}><Icon name="up" size={16}/></button><button onClick={()=>move(i,i+1)} disabled={i===result.stops.length-1} aria-label={`下移${p.name}`} className={`${subtle} size-11 px-0 disabled:opacity-50`}><Icon name="down" size={16}/></button><a className={subtle} href={directions(p,result.stops[i-1]||result.start)} target="_blank" rel="noreferrer">導航</a></div>)}
          {result.end&&<div className="flex items-center gap-2 rounded-xl border border-app-line p-2 text-sm"><span className="size-3 shrink-0 rounded-full bg-app-end"/><span className="flex-1 font-bold">{endLabel} · {distance(result.stops.at(-1)||result.start,result.end).toFixed(1)} 公里</span><a className={subtle} href={directions(result.end,result.stops.at(-1)||result.start)} target="_blank" rel="noreferrer">導航</a></div>}
          <div className="flex flex-wrap gap-2 border-t border-app-line pt-3"><PrimaryButton className="w-full" aria-haspopup="dialog" onClick={()=>setModal('route-share')}><Icon name="share" size={18}/>分享路線給朋友</PrimaryButton><button className={subtle} onClick={()=>setModal('trip')}><Icon name="save" size={17}/>{trips.some(t=>t.id===result.id)?'更新已儲存路線':'儲存路線'}</button><button className={subtle} onClick={()=>{setRouteView(routeBack);resetScroll()}}>返回{routeSections.find(([id])=>id===routeBack)?.[1]}</button></div>
        </section>
        <details className={`${panel} group overflow-hidden`}><summary className="flex min-h-12 cursor-pointer list-none items-center justify-between px-4 text-sm font-bold text-app-action-dark [&::-webkit-details-marker]:hidden"><span className="flex items-center gap-2"><Icon name="map" size={18}/>查看路線地圖</span><span className="transition-transform group-open:rotate-180"><Icon name="down" size={16}/></span></summary><MapView places={[]} route={result.stops} start={result.start} end={result.end||result.stops.at(-1)} onPick={open}/></details>
      </div>}
      {!detail&&!editing&&tab==='route'&&routeView==='saved'&&<div className="space-y-4"><p className="text-app-caption text-app-muted">在本次預覽中，主動儲存的路線會放在這裡。</p>{!trips.length&&<div className={`${panel} p-5 text-sm`}>目前沒有已儲存的路線。規劃完成後，可將路線存進資料夾。</div>}{[...new Set(trips.map(t=>t.folder))].map(folder=><section className={`${panel} p-4`} key={folder}><h2 className="flex items-center gap-2 text-lg font-extrabold"><Icon name="folder"/>{folder}</h2>{trips.filter(t=>t.folder===folder).map(t=><button key={t.id} className={`${subtle} mt-2 w-full justify-between text-left`} onClick={()=>openTrip(t,'saved')}><span className="min-w-0 break-words">{t.name} · {t.stops.length} 站</span><Icon name="right" size={16}/></button>)}</section>)}</div>}
      {!detail&&!editing&&tab==='route'&&routeView==='history'&&<div className="space-y-3"><p className="text-app-caption text-app-muted">本次預覽規劃過的路線會自動列在這裡，重新整理後會清空。</p>{!history.length?<div className={`${panel} p-5 text-sm`}><Icon name="clock"/><p className="mt-2 font-extrabold">還沒有規劃紀錄</p><p className="mt-1 text-app-muted">完成第一次路線規劃後，就能從這裡回看。</p><PrimaryButton className="mt-3" onClick={()=>{setRouteView('plan');resetScroll()}}>開始規劃</PrimaryButton></div>:history.map(t=><button type="button" onClick={()=>openTrip(trips.find(saved=>saved.id===t.id)||t,'history')} key={t.id} className={`${panel} flex min-h-18 w-full items-center gap-3 p-3 text-left hover:border-app-wisteria`}><span className="grid size-10 shrink-0 place-items-center rounded-xl bg-app-tint text-app-action-dark"><Icon name="clock" size={18}/></span><span className="min-w-0 flex-1"><strong className="block break-words text-app-body">{trips.find(saved=>saved.id===t.id)?.name||t.stops[0]?.name||'自訂路線'}</strong><span className="block text-app-caption text-app-muted">{tripDate.format(t.createdAt)} · {t.stops.length} 站</span></span><Icon name="right" size={16}/></button>)}</div>}

      {!detail&&!editing&&tab==='inbox'&&<div className="grid gap-3">{pending.length?pending.map(p=><article key={p.id} className={`${panel} flex items-start gap-3 p-3.5`}><Photo place={p} className="size-19 shrink-0 rounded-xl"/><div className="min-w-0 flex-1"><p className="text-app-caption font-bold text-app-muted">{p.source}</p><h2 className="mt-1 font-extrabold">{p.name.replace(/（[^）]*待確認）$/,'')}</h2><ul className="mt-2 flex flex-wrap gap-1.5" aria-label="待補資料及候選位置">{pendingReasons(p).map(reason=><li key={reason} className={`rounded-lg px-2 py-1 text-sm font-bold ${reason.startsWith('缺少')?'bg-[#fff2e4] text-[#75430f]':'bg-app-tint text-app-action-dark'}`}>{reason}</li>)}</ul><p className="mt-1.5 line-clamp-2 text-sm break-all text-app-muted">{p.text}</p><button className={`${subtle} mt-2`} onClick={()=>{setEditing(p);resetScroll()}}>{p.brandId?'選擇分店':'補齊地點資訊'}<Icon name="right" size={16}/></button></div></article>):<p className={`${panel} p-5 text-sm`}>所有地點都確認完成了。</p>}</div>}
      {editing&&(editing.brandId?<ConfirmBranch key={editing.id} pending={editing} places={places} confirm={branch=>{
        const saved=places.find(p=>p.id===branch.id)
        if(!saveCatalog(saved?places:[...places,branch],pending.filter(p=>p.id!==editing.id)))return
        setEditing(undefined);open(saved||branch)
        setNotice(saved?'已確認分店，未重複收藏':`已收藏：${branch.branchName}`)
      }} cancel={()=>{setEditing(undefined);resetScroll()}}/>:<EditPlace key={editing.id} place={editing} save={p=>{if(!saveCatalog([...places,p],pending.filter(item=>item.id!==p.id)))return;setEditing(undefined);setNotice('已確認並加入收藏');open(p)}} cancel={()=>{setEditing(undefined);resetScroll()}}/>)}
      </>}
    </main>

    {!showStyle&&!detail&&!editing&&tab==='route'&&routeView==='plan'&&<div className="flex shrink-0 items-center justify-between gap-3 border-t border-app-line bg-app-surface px-4 py-2.5"><span className="text-app-caption font-bold text-app-muted" aria-live="polite">{canPlan?`已選 ${selected.length}／8 個景點`:'選擇景點或指定終點'}</span><PrimaryButton disabled={!canPlan} onClick={plan}><Icon name="route" size={18}/>規劃路線</PrimaryButton></div>}
    <nav aria-label="主分頁" className="z-40 shrink-0 border-t border-app-line bg-app-surface shadow-[0_-5px_24px_#34325512]"><div className="grid grid-cols-4 gap-1 px-2 py-1.5">{tabs.map(([id,label,icon])=><button key={id} lang={id==='inbox'?'zh-Hant':'en'} aria-current={!showStyle&&tab===id?'page':undefined} onClick={()=>navigate(id)} className={`relative flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-xl px-1 text-sm font-bold ${!showStyle&&tab===id?'bg-app-tint text-app-action-dark':'text-app-muted hover:bg-app-tint'}`}><span className="relative"><Icon name={icon} size={20}/>{(id==='inbox'&&pending.length>0||id==='route'&&selected.length>0)&&<span className={`absolute -top-1.5 -right-3.5 min-w-[17px] rounded-full px-1 text-center text-xs leading-[17px] text-white ${id==='inbox'?'bg-[#ad351f]':'bg-app-action'}`}>{id==='inbox'?pending.length:selected.length}</span>}</span>{label}</button>)}</div><div aria-hidden="true" className="grid h-[max(15px,env(safe-area-inset-bottom))] place-items-center"><span className="h-1 w-[118px] rounded-full bg-app-ink"/></div></nav>
    <div aria-live="polite" className={`pointer-events-none absolute inset-x-4 z-50 flex justify-center ${!showStyle&&!detail&&!editing&&tab==='route'&&routeView==='plan'?'bottom-[calc(137px+max(15px,env(safe-area-inset-bottom)))]':'bottom-[calc(72px+max(15px,env(safe-area-inset-bottom)))]'}`}>{notice&&<span className="rounded-xl bg-app-toast px-4 py-2 text-sm font-bold text-white shadow-lg">{notice}</span>}</div>
    {modal&&<div aria-hidden="true" className="pointer-events-none absolute inset-0 z-50 bg-black/45"/>}
    {modal&&<Modal key={modal} close={()=>{setModal(undefined);if(modal==='guide')setTimeout(()=>guideTrigger.current?.focus({preventScroll:true}),0)}} immersive={modal==='guide'}>
      {modal==='appearance'&&<div className="space-y-3"><h2 id="dialog-title" className="pr-11 font-display text-2xl font-extrabold">外觀設定</h2><p className="text-sm text-app-muted">選擇淺色或深色，會立即套用到整個 App。本次預覽重整後會還原。</p><AppearanceChoices appearance={appearance} onChange={setAppearance}/><PrimaryButton className="w-full" onClick={()=>setModal(undefined)}>完成</PrimaryButton></div>}
      {modal==='guide'&&<AppGuide activate={openGuideTopic}/>}
      {modal==='route-share'&&result&&<RouteShare trip={result} text={shareText}/>}
      {modal==='share'&&<form onSubmit={share} className="space-y-3 pr-0"><span className="grid size-11 place-items-center rounded-xl bg-app-tint text-app-action-dark"><Icon name="plus"/></span><h2 id="dialog-title" className="text-xl font-extrabold">匯入社群貼文</h2><p className="text-sm text-app-muted">貼上 Instagram 或 Threads 連結。這個原型只會保存連結，不會自動讀取貼文內容。</p><label className="block space-y-1 text-sm font-bold"><span>貼文連結</span><input ref={shareRef} className={field} type="url" placeholder="https://www.instagram.com/p/…" required onChange={e=>e.currentTarget.setCustomValidity('')}/></label><button className={`${primary} w-full`} type="submit">加入待確認</button></form>}
      {modal==='shared'&&<div className="space-y-3"><span className="grid size-11 place-items-center rounded-xl bg-app-tint text-app-action-dark"><Icon name="check"/></span><h2 id="dialog-title" className="text-xl font-extrabold">已加入待確認</h2><p className="text-sm text-app-muted">貼文連結已保留。補上店名和地址後，這筆地點才會出現在收藏與地圖。</p><PrimaryButton className="w-full" onClick={confirmImported}>確認這筆地點<Icon name="right" size={17}/></PrimaryButton><button type="button" className={`${subtle} w-full`} onClick={()=>setModal(undefined)}>稍後再確認</button></div>}
      {modal==='trip'&&result&&<form className="space-y-3" onSubmit={e=>{e.preventDefault();const data=new FormData(e.currentTarget);const saved={...result,name:String(data.get('name')).trim()||'未命名行程',folder:String(data.get('folder')).trim()||'未分類'};setTrips(previous=>[saved,...previous.filter(t=>t.id!==saved.id)]);setResult(saved);setModal(undefined);setNotice('已儲存路線')}}><h2 id="dialog-title" className="pr-11 text-xl font-extrabold">儲存這條路線</h2><label className="block text-sm font-bold">路線名稱<input name="name" defaultValue={result.name} className={`${field} mt-1`} placeholder="週末新竹散步" required/></label><label className="block text-sm font-bold">資料夾<input name="folder" defaultValue={result.folder} className={`${field} mt-1`} list="folders" placeholder="新竹一日遊" required/><datalist id="folders">{[...new Set(trips.map(t=>t.folder))].map(f=><option key={f} value={f}/>)}</datalist></label><PrimaryButton type="submit" className="w-full">儲存路線</PrimaryButton></form>}
    </Modal>}
    </div>
   </div>
  </div>
}
function EditPlace({place,save,cancel}:{place:Place;save:(p:Place)=>void;cancel:()=>void}) {
  const [draft,setDraft]=useState({...place,name:place.name.includes('店名待確認')?'':place.name.replace(/（[^）]*待確認）$/,'')})
  const [candidate,setCandidate]=useState<number>()
  const editFields=[['name','店名'],['area','地區'],['address','地址'],['time','營業時間']] as const
  const options=candidateOptions(place)
  return <form onSubmit={e=>{e.preventDefault();save(draft)}} className="grid min-w-0 grid-cols-1 items-start gap-4">
    {/^\s*https?:\/\//.test(place.text)&&<section className={`${panel} flex flex-wrap items-center justify-between gap-2 px-4 py-2`}><p className="flex items-center gap-2 text-sm font-bold"><SourceMark source={place.source}/>{place.source} 貼文</p><a className="inline-flex min-h-11 items-center gap-1 text-sm font-bold text-app-action-dark" href={place.text} target="_blank" rel="noreferrer">查看原始貼文<Icon name="arrow" size={16}/></a></section>}
    <section className={`${panel} space-y-3 p-4`}>{editFields.map(([key,label])=><label key={key} className="block space-y-1 text-sm font-bold"><span>{label}</span><input className={field} required={key!=='time'} value={draft[key]} onChange={e=>setDraft({...draft,[key]:e.target.value})}/></label>)}<p className="text-sm font-bold">分類</p><div className="flex flex-wrap gap-2">{categories.map(([name,color,ink,icon],i)=><button type="button" key={name} aria-pressed={draft.cat===i} onClick={()=>setDraft({...draft,cat:i})} className={subtle} style={{...categoryTone(color,ink,draft.cat===i?18:5),borderColor:draft.cat===i?color:undefined}}><Icon name={icon} size={17}/>{name}</button>)}</div></section>
    <section className={`${panel} overflow-hidden`}><div className="space-y-2 p-4"><h2 className="text-lg font-extrabold">{options.length?`${options.length} 個候選位置`:'手動設定位置'}</h2><p className="text-sm text-app-muted">{options.length?'以下為示範候選；也可以直接點選地圖上的位置。':'這筆貼文沒有候選位置，可在示意地圖上點選，或輸入座標。'}</p>{options.map(p=><button type="button" className={`${subtle} w-full justify-between`} aria-pressed={candidate===p.id} key={p.id} onClick={()=>{setCandidate(p.id);setDraft({...draft,name:p.name,address:p.address,area:p.area,time:p.time,cat:p.cat,x:p.x,y:p.y,lat:p.lat,lng:p.lng})}}>{p.name}<Icon name={candidate===p.id?'check':'pin'} size={16}/></button>)}</div>
      <MapView places={[draft]} compact onPosition={(x,y)=>{setCandidate(undefined);setDraft({...draft,x,y,lat:24.842-y*.00057,lng:120.912+x*.001})}}/><div className="space-y-3 p-4"><div className="grid grid-cols-2 gap-2">{(['lat','lng'] as const).map((key,i)=><label className="text-sm font-bold" key={key}>{i?'經度':'緯度'}<input required type="number" min={i?-180:-90} max={i?180:90} step="any" value={Number.isFinite(draft[key])?Number(draft[key].toFixed(6)):''} className={`${field} mt-1`} onChange={e=>{const val=e.target.valueAsNumber;setCandidate(undefined);setDraft({...draft,[key]:val,[key==='lat'?'y':'x']:Number.isFinite(val)?Math.max(4,Math.min(96,key==='lat'?(24.842-val)/.00057:(val-120.912)/.001)):50})}}/></label>)}</div><div className="flex flex-wrap gap-2"><button type="submit" className={primary}><Icon name="check" size={17}/>確認並加入收藏</button><button type="button" onClick={cancel} className={subtle}>取消</button></div></div></section>
  </form>
}
