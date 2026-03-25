import { useState } from "react";

const font = `"Instrument Serif", Georgia, serif`;
const sans = `"DM Sans", -apple-system, sans-serif`;

const PHOTOS = [
  {
    id: "p1", filename: "DSC_4872.CR3",
    thumb: "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?w=400&h=300&fit=crop",
    full: "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?w=1200&fit=crop",
    cam: "Canon EOS R5", lens: "RF 24-70mm f/2.8L",
    focal: 35, ap: 2.8, ss: "1/500", iso: 400,
    date: "2025-11-14T17:23:00",
    lat: 35.6762, lng: 139.6503,
    country: "Japan", city: "Tokyo", loc: "Shibuya Crossing", cat: "street",
    scene: "Bustling intersection with crowds under neon-lit buildings at golden hour",
    tags: ["street", "crowd", "neon", "golden hour", "urban"],
    caption: "Golden hour chaos at Shibuya Crossing \u2014 the light was hitting the buildings just right, turning the whole intersection into this amber-soaked dreamscape. Shot wide at 35mm to capture the scale. Sometimes the best street photography is just standing still and letting the city move around you.",
    hashtags: ["#shibuya", "#tokyo", "#streetphotography", "#goldenhour", "#canoneosr5", "#35mm", "#japantravel", "#urbanphotography", "#citylights", "#travelphoto"],
    script: "You know that feeling when a city just clicks? I'm standing at Shibuya Crossing and the golden hour light is painting everything amber. Shot this on my Canon R5 at 35mm wide open. The trick? Don't freeze the motion. Let the city blur around you. Follow for more Japan tips!",
    trip: "t1",
  },
  {
    id: "p2", filename: "DSC_4901.CR3",
    thumb: "https://images.unsplash.com/photo-1490806843957-31f4c9a91c65?w=400&h=300&fit=crop",
    full: "https://images.unsplash.com/photo-1490806843957-31f4c9a91c65?w=1200&fit=crop",
    cam: "Canon EOS R5", lens: "RF 70-200mm f/2.8L",
    focal: 135, ap: 4, ss: "1/1000", iso: 200,
    date: "2025-11-16T06:45:00",
    lat: 35.3606, lng: 138.7274,
    country: "Japan", city: "Fujinomiya", loc: "Mt. Fuji", cat: "landscape",
    scene: "Snow-capped Mount Fuji above misty treeline with clear morning sky",
    tags: ["mountain", "fuji", "snow", "sunrise", "landscape"],
    caption: "Fuji at first light \u2014 woke up at 4am and nature decided to cooperate. The 135mm compression stacks those mist layers beautifully. Today was one of those days.",
    hashtags: ["#mtfuji", "#landscapephotography", "#sunrise", "#japan", "#canonrf70200", "#naturephotography", "#mountainview", "#travelasia"],
    script: "Four AM wake-up in Fujinomiya. Was it worth it? Look at this. Mount Fuji at sunrise with incredible mist layers. 70-200 at 135mm makes the layers stack. Pro tip: check weather the night before. You want clear skies with valley fog.",
    trip: "t1",
  },
  {
    id: "p3", filename: "IMG_2341.CR3",
    thumb: "https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?w=400&h=300&fit=crop",
    full: "https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?w=1200&fit=crop",
    cam: "Canon EOS R6 II", lens: "RF 50mm f/1.2L",
    focal: 50, ap: 1.4, ss: "1/2000", iso: 100,
    date: "2026-01-08T16:30:00",
    lat: 48.8566, lng: 2.3522,
    country: "France", city: "Paris", loc: "Le Marais", cat: "street",
    scene: "Sunlit cobblestone street with warm afternoon light and long shadows",
    tags: ["paris", "street", "cobblestone", "warm light"],
    caption: "Le Marais in that late afternoon light Paris does better than anywhere. The 50mm f/1.2 at 1.4 \u2014 bokeh so creamy it should be illegal. These cobblestone streets tell stories in every crack.",
    hashtags: ["#paris", "#lemarais", "#streetphotography", "#50mm", "#bokeh", "#canonr6", "#parisstreets", "#francephotography"],
    script: "Paris doesn't need a filter. Walking Le Marais with the 50mm 1.2 wide open. This late afternoon light does all the work. The RF 50 is my favorite for street \u2014 the bokeh at 1.4 is unreal. Tip: skip tourist spots at midday, come at 4 PM.",
    trip: "t2",
  },
  {
    id: "p4", filename: "IMG_2399.CR3",
    thumb: "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=400&h=300&fit=crop",
    full: "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=1200&fit=crop",
    cam: "Canon EOS R6 II", lens: "RF 15-35mm f/2.8L",
    focal: 15, ap: 8, ss: "1/250", iso: 100,
    date: "2026-01-09T07:15:00",
    lat: 48.8584, lng: 2.2945,
    country: "France", city: "Paris", loc: "Trocad\u00e9ro", cat: "architecture",
    scene: "Eiffel Tower from Trocad\u00e9ro gardens at sunrise with golden light",
    tags: ["eiffel tower", "sunrise", "architecture", "golden"],
    caption: "Yes, everyone shoots the Eiffel Tower from Trocad\u00e9ro. But have you been here at sunrise when nobody's around? 15mm ultra-wide, f/8 for front-to-back sharpness. Morning light turns iron into gold.",
    hashtags: ["#eiffeltower", "#paris", "#architecturephotography", "#sunrise", "#wideangle", "#trocadero"],
    script: null,
    trip: "t2",
  },
  {
    id: "p5", filename: "DSC_5102.CR3",
    thumb: "https://images.unsplash.com/photo-1506929562872-bb421503ef21?w=400&h=300&fit=crop",
    full: "https://images.unsplash.com/photo-1506929562872-bb421503ef21?w=1200&fit=crop",
    cam: "Canon EOS R5", lens: "RF 24-70mm f/2.8L",
    focal: 24, ap: 11, ss: "1/500", iso: 100,
    date: "2026-02-20T10:00:00",
    lat: -8.4095, lng: 115.1889,
    country: "Indonesia", city: "Bali", loc: "Uluwatu Beach", cat: "landscape",
    scene: "Turquoise ocean waves on white sand with dramatic cliffs",
    tags: ["beach", "ocean", "tropical", "waves", "cliff"],
    caption: "Uluwatu from above \u2014 that water color isn't edited, it actually looks like this. 24mm wide at f/11 to keep cliffs and waves sharp. Bali keeps surprising me.",
    hashtags: ["#bali", "#uluwatu", "#beachphotography", "#landscape", "#indonesia", "#oceanview", "#canonr5"],
    script: "This water color is straight out of camera. No saturation, no grading. Uluwatu Beach, Bali. Canon R5 at 24mm f/11. Trick: shoot between 9-11 AM when sun penetrates water without harsh highlights. Save this for your Bali trip!",
    trip: "t3",
  },
];

const TRIPS = [
  { id: "t1", title: "Japan Autumn 2025", dates: "Nov 10\u201322", n: 2 },
  { id: "t2", title: "Paris Winter 2026", dates: "Jan 5\u201315", n: 2 },
  { id: "t3", title: "Bali Adventure", dates: "Feb 18\u201328", n: 1 },
];

const Pin = () => <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5A2.5 2.5 0 1112 6.5a2.5 2.5 0 010 5z"/></svg>;
const Copy = () => <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>;
const Back = () => <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>;
const Play = () => <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><polygon points="5,3 19,12 5,21"/></svg>;

function Stat({ label, value, sub }) {
  return (
    <div style={{ padding: "16px 20px", background: "#fff", border: "1px solid #e8e6df", borderRadius: 10 }}>
      <div style={{ fontSize: 11, color: "#8b8880", textTransform: "uppercase", letterSpacing: 1, marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: 26, fontFamily: font, color: "#1a1a18" }}>{value}</div>
      {sub && <div style={{ fontSize: 11, color: "#8B7355", marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

function WorldMap({ photos, onSelect }) {
  const toX = lng => ((lng + 180) / 360) * 680;
  const toY = lat => ((90 - lat) / 180) * 380;
  return (
    <div style={{ background: "#fff", border: "1px solid #e8e6df", borderRadius: 14, overflow: "hidden" }}>
      <div style={{ padding: "12px 18px", borderBottom: "1px solid #e8e6df", display: "flex", justifyContent: "space-between" }}>
        <span style={{ fontSize: 14, fontWeight: 500 }}>Photo locations</span>
        <span style={{ fontSize: 12, color: "#8b8880" }}>{photos.length} photos \u00b7 {new Set(photos.map(p => p.country)).size} countries</span>
      </div>
      <div style={{ background: "#F0EDE6", padding: 16 }}>
        <svg viewBox="0 0 680 380" width="100%" style={{ display: "block" }}>
          <rect width="680" height="380" fill="#E8E4DA" rx="6"/>
          <ellipse cx="170" cy="170" rx="100" ry="70" fill="#D4CFC3" opacity=".5"/>
          <ellipse cx="350" cy="150" rx="120" ry="80" fill="#D4CFC3" opacity=".5"/>
          <ellipse cx="520" cy="190" rx="80" ry="60" fill="#D4CFC3" opacity=".5"/>
          {TRIPS.map(trip => {
            const tp = photos.filter(p => p.trip === trip.id).sort((a,b) => new Date(a.date) - new Date(b.date));
            if (tp.length < 2) return null;
            return <polyline key={trip.id} points={tp.map(p => `${toX(p.lng)},${toY(p.lat)}`).join(" ")} fill="none" stroke="#8B7355" strokeWidth="1" strokeDasharray="4 4" opacity=".4"/>;
          })}
          {photos.map(p => {
            const x = toX(p.lng), y = toY(p.lat);
            return (
              <g key={p.id} onClick={() => onSelect(p)} style={{ cursor: "pointer" }}>
                <circle cx={x} cy={y} r="12" fill="#8B7355" opacity=".15"/>
                <circle cx={x} cy={y} r="5" fill="#8B7355" stroke="#fff" strokeWidth="1.5"/>
                <text x={x} y={y - 14} textAnchor="middle" fontSize="10" fontWeight="500" fill="#5a5549" fontFamily={sans}>{p.city}</text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

function PhotoGrid({ photos, onSelect }) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: 14 }}>
      {photos.map(p => (
        <div key={p.id} onClick={() => onSelect(p)} style={{
          cursor: "pointer", borderRadius: 10, overflow: "hidden",
          border: "1px solid #e8e6df", background: "#fff", transition: "transform 0.15s, box-shadow 0.15s",
        }} onMouseEnter={e => { e.currentTarget.style.transform = "translateY(-2px)"; e.currentTarget.style.boxShadow = "0 6px 20px rgba(0,0,0,0.07)"; }}
           onMouseLeave={e => { e.currentTarget.style.transform = "none"; e.currentTarget.style.boxShadow = "none"; }}>
          <div style={{ position: "relative", paddingTop: "66%", overflow: "hidden" }}>
            <img src={p.thumb} alt={p.loc} style={{ position: "absolute", top: 0, left: 0, width: "100%", height: "100%", objectFit: "cover" }}/>
            <div style={{ position: "absolute", bottom: 6, left: 6, display: "flex", gap: 4 }}>
              <span style={{ background: "rgba(0,0,0,.6)", color: "#fff", padding: "2px 8px", borderRadius: 5, fontSize: 11, fontWeight: 500 }}>{p.cat}</span>
              <span style={{ background: "rgba(139,115,85,.85)", color: "#fff", padding: "2px 8px", borderRadius: 5, fontSize: 11, fontWeight: 500 }}>AI</span>
            </div>
          </div>
          <div style={{ padding: "10px 12px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 5, marginBottom: 4 }}>
              <span style={{ color: "#8B7355" }}><Pin/></span>
              <span style={{ fontSize: 13, fontWeight: 500 }}>{p.loc}</span>
              <span style={{ fontSize: 11, color: "#8b8880" }}>{p.city}</span>
            </div>
            <div style={{ fontSize: 11, color: "#6b6960", fontFamily: "monospace" }}>{p.focal}mm f/{p.ap} {p.ss} ISO{p.iso}</div>
            <div style={{ fontSize: 11, color: "#a09c93", marginTop: 3 }}>{p.cam}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

function Detail({ photo: p, onBack }) {
  const [copied, setCopied] = useState(null);
  const [tab, setTab] = useState("caption");
  const copy = (text, id) => { navigator.clipboard.writeText(text).catch(()=>{}); setCopied(id); setTimeout(() => setCopied(null), 1500); };

  return (
    <div>
      <button onClick={onBack} style={{ display: "flex", alignItems: "center", gap: 6, background: "none", border: "none", cursor: "pointer", fontSize: 13, color: "#6b6960", marginBottom: 14, fontFamily: sans }}><Back/> Back</button>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 360px", gap: 20, alignItems: "start" }}>
        <div>
          <div style={{ borderRadius: 14, overflow: "hidden", border: "1px solid #e8e6df" }}>
            <img src={p.full} alt={p.loc} style={{ width: "100%", display: "block" }}/>
          </div>
          <div style={{ display: "flex", gap: 20, padding: "14px 0", marginTop: 10, borderTop: "1px solid #e8e6df", borderBottom: "1px solid #e8e6df", flexWrap: "wrap" }}>
            {[{l:"Camera",v:p.cam.split(" ").slice(1).join(" ")},{l:"Lens",v:p.lens.split(" ").slice(1,3).join(" ")},{l:"Focal",v:`${p.focal}mm`},{l:"Aperture",v:`f/${p.ap}`},{l:"Shutter",v:p.ss},{l:"ISO",v:p.iso}].map(x => (
              <div key={x.l}>
                <div style={{ fontSize: 10, color: "#a09c93", textTransform: "uppercase", letterSpacing: .8, marginBottom: 2 }}>{x.l}</div>
                <div style={{ fontSize: 13, fontWeight: 500, fontFamily: "monospace" }}>{x.v}</div>
              </div>
            ))}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 10 }}>
            <span style={{ color: "#8B7355" }}><Pin/></span>
            <span style={{ fontSize: 14, fontWeight: 500 }}>{p.loc}</span>
            <span style={{ fontSize: 13, color: "#8b8880" }}>{p.city}, {p.country}</span>
            <span style={{ fontSize: 12, color: "#a09c93", marginLeft: "auto" }}>{new Date(p.date).toLocaleDateString("en-US",{year:"numeric",month:"long",day:"numeric"})}</span>
          </div>
          <div style={{ marginTop: 14, padding: 14, background: "#F5F3EE", borderRadius: 10 }}>
            <div style={{ fontSize: 11, color: "#8B7355", fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 6 }}>Scene analysis</div>
            <p style={{ fontSize: 13, color: "#3d3d3a", margin: "0 0 8px", lineHeight: 1.6 }}>{p.scene}</p>
            <div style={{ display: "flex", gap: 5, flexWrap: "wrap" }}>
              {p.tags.map(t => <span key={t} style={{ padding: "2px 9px", borderRadius: 16, fontSize: 11, background: "#E8E4DA", color: "#5a5549" }}>{t}</span>)}
            </div>
          </div>
        </div>
        <div style={{ position: "sticky", top: 72 }}>
          <div style={{ background: "#fff", border: "1px solid #e8e6df", borderRadius: 14, overflow: "hidden" }}>
            <div style={{ padding: "14px 18px", borderBottom: "1px solid #e8e6df" }}>
              <div style={{ fontSize: 15, fontWeight: 500 }}>Generated content</div>
              <div style={{ fontSize: 11, color: "#8b8880", marginTop: 2 }}>Claude AI</div>
            </div>
            <div style={{ display: "flex", borderBottom: "1px solid #e8e6df" }}>
              {["caption","hashtags","script"].map(t => (
                <button key={t} onClick={() => setTab(t)} style={{
                  flex: 1, padding: "9px 0", border: "none", cursor: "pointer", fontSize: 12, fontWeight: 500, fontFamily: sans,
                  textTransform: "capitalize", background: tab === t ? "#F5F3EE" : "transparent",
                  color: tab === t ? "#1a1a18" : "#8b8880", borderBottom: tab === t ? "2px solid #8B7355" : "2px solid transparent",
                }}>{t}</button>
              ))}
            </div>
            <div style={{ padding: 18 }}>
              {tab === "caption" && (
                <div>
                  <p style={{ fontSize: 13, lineHeight: 1.7, color: "#3d3d3a", margin: 0 }}>{p.caption}</p>
                  <button onClick={() => copy(p.caption,"c")} style={{ marginTop: 10, display: "flex", alignItems: "center", gap: 5, padding: "7px 14px", borderRadius: 7, border: "1px solid #e8e6df", background: "#fff", cursor: "pointer", fontSize: 12, fontFamily: sans, color: "#6b6960" }}>
                    <Copy/> {copied === "c" ? "Copied!" : "Copy"}
                  </button>
                </div>
              )}
              {tab === "hashtags" && (
                <div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                    {p.hashtags.map(h => <span key={h} style={{ padding: "4px 10px", borderRadius: 16, fontSize: 12, background: "#F5F3EE", color: "#8B7355", fontWeight: 500 }}>{h}</span>)}
                  </div>
                  <button onClick={() => copy(p.hashtags.join(" "),"h")} style={{ marginTop: 10, display: "flex", alignItems: "center", gap: 5, padding: "7px 14px", borderRadius: 7, border: "1px solid #e8e6df", background: "#fff", cursor: "pointer", fontSize: 12, fontFamily: sans, color: "#6b6960" }}>
                    <Copy/> {copied === "h" ? "Copied!" : "Copy all"}
                  </button>
                </div>
              )}
              {tab === "script" && (
                <div>
                  {p.script ? (
                    <>
                      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 10, padding: "7px 10px", background: "#F5F3EE", borderRadius: 7 }}>
                        <span style={{ color: "#8B7355" }}><Play/></span>
                        <span style={{ fontSize: 11, fontWeight: 500, color: "#8B7355" }}>Shorts script ~30s</span>
                      </div>
                      <p style={{ fontSize: 13, lineHeight: 1.8, color: "#3d3d3a", margin: 0, fontStyle: "italic" }}>"{p.script}"</p>
                      <button onClick={() => copy(p.script,"s")} style={{ marginTop: 10, display: "flex", alignItems: "center", gap: 5, padding: "7px 14px", borderRadius: 7, border: "1px solid #e8e6df", background: "#fff", cursor: "pointer", fontSize: 12, fontFamily: sans, color: "#6b6960" }}>
                        <Copy/> {copied === "s" ? "Copied!" : "Copy script"}
                      </button>
                    </>
                  ) : (
                    <p style={{ fontSize: 13, color: "#a09c93", textAlign: "center", padding: "16px 0" }}>Script not generated yet</p>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function Portfolio() {
  return (
    <div>
      <div style={{ textAlign: "center", padding: "50px 20px 36px", background: "linear-gradient(180deg,#F5F3EE,#FAFAF7)", borderRadius: 18, marginBottom: 28 }}>
        <div style={{ width: 64, height: 64, borderRadius: "50%", margin: "0 auto 14px", background: "#8B7355", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 24, color: "#fff", fontFamily: font }}>B</div>
        <h2 style={{ fontFamily: font, fontSize: 28, fontWeight: 400, margin: "0 0 6px" }}>Boseong's Travel Journal</h2>
        <p style={{ fontSize: 13, color: "#8b8880", margin: 0 }}>{PHOTOS.length} photos \u00b7 {new Set(PHOTOS.map(p => p.country)).size} countries</p>
      </div>
      {TRIPS.map(trip => {
        const tp = PHOTOS.filter(p => p.trip === trip.id);
        return (
          <div key={trip.id} style={{ marginBottom: 36 }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 14 }}>
              <h3 style={{ fontFamily: font, fontSize: 22, fontWeight: 400, margin: 0 }}>{trip.title}</h3>
              <span style={{ fontSize: 12, color: "#8b8880" }}>{trip.dates}</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: tp.length === 1 ? "1fr" : "repeat(auto-fill, minmax(300px, 1fr))", gap: 14 }}>
              {tp.map(p => (
                <div key={p.id} style={{ borderRadius: 10, overflow: "hidden", border: "1px solid #e8e6df" }}>
                  <img src={p.thumb} alt={p.loc} style={{ width: "100%", height: 220, objectFit: "cover", display: "block" }}/>
                  <div style={{ padding: "12px 14px", background: "#fff" }}>
                    <div style={{ fontFamily: font, fontSize: 17, marginBottom: 5 }}>{p.loc}</div>
                    <p style={{ fontSize: 12, color: "#5a5549", lineHeight: 1.6, margin: "0 0 8px" }}>{p.caption.slice(0,140)}...</p>
                    <div style={{ fontSize: 11, color: "#a09c93", fontFamily: "monospace" }}>{p.cam.split(" ").slice(1).join(" ")} \u00b7 {p.focal}mm f/{p.ap}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default function App() {
  const [view, setView] = useState("dash");
  const [sel, setSel] = useState(null);
  const countries = new Set(PHOTOS.map(p => p.country)).size;
  const shorts = PHOTOS.filter(p => p.script).length;

  const go = p => { setSel(p); setView("detail"); };
  const nav = v => { setView(v); setSel(null); };

  return (
    <div style={{ minHeight: "100vh", background: "#FAFAF7", color: "#1a1a18", fontFamily: sans }}>
      <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=DM+Sans:wght@400;500;600&display=swap" rel="stylesheet"/>
      <nav style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "14px 28px", borderBottom: "1px solid #e8e6df", background: "rgba(250,250,247,.92)", backdropFilter: "blur(10px)", position: "sticky", top: 0, zIndex: 50 }}>
        <div style={{ fontFamily: font, fontSize: 24, letterSpacing: -.6 }}>Geo<span style={{ color: "#8B7355" }}>Lens</span></div>
        <div style={{ display: "flex", gap: 6 }}>
          {[{id:"dash",label:"Dashboard"},{id:"map",label:"Map"},{id:"portfolio",label:"Portfolio"}].map(n => (
            <button key={n.id} onClick={() => nav(n.id)} style={{
              padding: "5px 14px", borderRadius: 18, border: "none", cursor: "pointer",
              fontSize: 13, fontFamily: sans, fontWeight: 500, transition: "all .15s",
              background: (view === n.id || (view === "detail" && n.id === "dash")) ? "#1a1a18" : "transparent",
              color: (view === n.id || (view === "detail" && n.id === "dash")) ? "#FAFAF7" : "#6b6960",
            }}>{n.label}</button>
          ))}
        </div>
      </nav>

      <main style={{ maxWidth: 1120, margin: "0 auto", padding: "22px 28px" }}>
        {view === "dash" && (
          <div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: 10, marginBottom: 24 }}>
              <Stat label="Photos" value={PHOTOS.length}/>
              <Stat label="Countries" value={countries}/>
              <Stat label="Trips" value={TRIPS.length}/>
              <Stat label="Shorts" value={shorts} sub="videos ready"/>
              <Stat label="Top camera" value="R5" sub="Canon EOS R5"/>
              <Stat label="Fav focal" value="35mm"/>
            </div>
            <div style={{ marginBottom: 24 }}><WorldMap photos={PHOTOS} onSelect={go}/></div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h2 style={{ fontFamily: font, fontSize: 20, fontWeight: 400, margin: 0 }}>Recent photos</h2>
              <span style={{ fontSize: 12, color: "#8b8880" }}>{PHOTOS.length} total</span>
            </div>
            <PhotoGrid photos={PHOTOS} onSelect={go}/>
          </div>
        )}
        {view === "map" && (
          <div>
            <h2 style={{ fontFamily: font, fontSize: 20, fontWeight: 400, margin: "0 0 14px" }}>World map</h2>
            <WorldMap photos={PHOTOS} onSelect={go}/>
            <h3 style={{ fontFamily: font, fontSize: 17, fontWeight: 400, margin: "20px 0 10px" }}>Trips</h3>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
              {TRIPS.map(t => (
                <div key={t.id} style={{ padding: "14px 18px", background: "#fff", border: "1px solid #e8e6df", borderRadius: 10 }}>
                  <div style={{ fontSize: 14, fontWeight: 500 }}>{t.title}</div>
                  <div style={{ fontSize: 12, color: "#8b8880", marginTop: 3 }}>{t.dates} \u2014 {t.n} photos</div>
                </div>
              ))}
            </div>
          </div>
        )}
        {view === "detail" && sel && <Detail photo={sel} onBack={() => nav("dash")}/>}
        {view === "portfolio" && <Portfolio/>}
      </main>
    </div>
  );
}
