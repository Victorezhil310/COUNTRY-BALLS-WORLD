// Browser-Native Deterministic Countryballs & History Shorts Studio Engine (v1.1)
// Uses WebCodecs (VideoEncoder + AudioEncoder) + mp4-muxer (fastStart) for guaranteed
// exact-FPS, seekable, universally playable H.264/AAC MP4s — even in throttled/mobile tabs!
import { ArrayBufferTarget, Muxer } from "./vendor/mp4-muxer.js";
import { ArrayBufferTarget as WebmArrayBufferTarget, Muxer as WebmMuxer } from "./vendor/webm-muxer.js";

const HISTORICAL_SNAPSHOT_YEARS = [-500, 100, 500, 1000, 1279, 1492, 1650, 1715, 1815, 1880, 1914, 1938, 1945, 1960, 1994];

const RESOLUTION_MAP = {
  "720p": [720, 1280],
  "1080p": [1080, 1920],
  "1440p": [1440, 2560],
  "4K": [2160, 3840],
};

const HISTORICAL_FLAG_SVGS = {
  empire_roman: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480"><rect width="640" height="480" fill="#8b0000"/><rect x="24" y="24" width="592" height="432" fill="none" stroke="#d4af37" stroke-width="18"/><circle cx="320" cy="240" r="128" fill="none" stroke="#d4af37" stroke-width="14"/><text x="320" y="268" text-anchor="middle" font-family="Georgia,serif" font-weight="bold" font-size="96" fill="#f6d365">SPQR</text></svg>`,
  empire_ottoman: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480"><rect width="640" height="480" fill="#c8102e"/><circle cx="290" cy="240" r="112" fill="#fff"/><circle cx="322" cy="240" r="90" fill="#c8102e"/><polygon points="445,240 410,252 422,286 392,262 362,284 374,248 344,226 381,226 392,190 404,226" fill="#fff"/></svg>`,
  empire_mongol: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480"><rect width="640" height="480" fill="#1e3a8a"/><circle cx="320" cy="260" r="95" fill="#fbbf24"/><circle cx="320" cy="145" r="42" fill="#fbbf24"/><polygon points="320,65 345,112 295,112" fill="#ef4444"/></svg>`,
  empire_ussr: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480"><rect width="640" height="480" fill="#cc0000"/><circle cx="170" cy="140" r="64" fill="none" stroke="#ffd700" stroke-width="20"/><rect x="135" y="95" width="70" height="26" transform="rotate(-35 170 108)" fill="#ffd700"/><polygon points="170,42 178,66 204,66 183,81 191,105 170,90 149,105 157,81 136,66 162,66" fill="#ffd700"/></svg>`,
  empire_byzantine: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480"><rect width="640" height="480" fill="#6b0f1a"/><rect x="285" y="40" width="70" height="400" fill="#eab308"/><rect x="120" y="205" width="400" height="70" fill="#eab308"/><circle cx="195" cy="125" r="32" fill="none" stroke="#eab308" stroke-width="14"/><circle cx="445" cy="125" r="32" fill="none" stroke="#eab308" stroke-width="14"/><circle cx="195" cy="355" r="32" fill="none" stroke="#eab308" stroke-width="14"/><circle cx="445" cy="355" r="32" fill="none" stroke="#eab308" stroke-width="14"/></svg>`,
};

const CURATED_TOPICS = [
  {
    topic_title: "Why France's Longest Border Is With Brazil",
    topic_category: "Unexpected Facts About Nations",
    era_year: 2026,
    is_historical: false,
    era_label: "Modern Geography",
    music_mood: "comedy",
    wiki_slug: "French_Guiana",
    lat: 3.5, lon: -53.0,
    characters: [
      { name: "France", iso2: "fr", accessory: "beret" },
      { name: "Brazil", iso2: "br", accessory: "none" },
      { name: "Spain", iso2: "es", accessory: "none" },
    ],
    fact_check_summary: "France shares a 730 km land border with Brazil via French Guiana, longer than its 623 km border with Spain.",
    beats: [
      { stype: "hybrid_map_balls", text: "Ask anyone which country shares France's longest land border, and they always guess Spain!", sfx: "pop", zoom: 3.4, zt: 4.3, lat: 46.2, lon: 2.0, focus: ["France", "Spain"], markers: [{ label: "Pyrenees (623 km)", lat: 42.7, lon: 0.9, kind: "landmark" }], actors: [{ name: "France", iso2: "fr", expr: "smug", pos: "left", tag: "Guess who!", acc: "beret" }, { name: "Spain", iso2: "es", expr: "curious", pos: "right", tag: "Me obviously?", acc: "none" }], kw: ["longest", "Spain"] },
      { stype: "hybrid_map_balls", text: "Surprise! It's 730 kilometers long — deep in South America with Brazil!", sfx: "ping", zoom: 2.3, zt: 3.5, lat: 3.5, lon: -53.0, focus: ["France", "Brazil"], markers: [{ label: "French Guiana (730 km)", lat: 4.0, lon: -53.0, kind: "landmark" }], route: { fl: 48.8, fo: 2.3, tl: 4.9, to: -52.3, style: "trade" }, actors: [{ name: "France", iso2: "fr", expr: "happy", pos: "left", tag: "Surprise!", acc: "beret" }, { name: "Brazil", iso2: "br", expr: "shocked", pos: "right", tag: "WAIT WHAT?!", acc: "none" }], kw: ["730", "Brazil"] },
      { stype: "animated_map", text: "French Guiana is legally part of France, using the Euro and launching Europe's rockets in Kourou!", sfx: "whoosh", zoom: 3.6, zt: 4.8, lat: 5.1, lon: -52.7, focus: ["France", "Brazil"], markers: [{ label: "Kourou Spaceport", lat: 5.16, lon: -52.65, kind: "landmark" }], actors: [{ name: "France", iso2: "fr", expr: "heroic", pos: "center", tag: "12 Time Zones!", acc: "beret" }], kw: ["Euro", "Kourou"] },
      { stype: "hybrid_map_balls", text: "That's 100% true geography — hit like and subscribe for more Countryballs facts!", sfx: "sparkle", zoom: 2.1, zt: 2.7, lat: 15.0, lon: -28.0, focus: ["France", "Brazil", "Spain"], markers: [{ label: "730 km Border", lat: 4.0, lon: -53.0, kind: "landmark" }], actors: [{ name: "Spain", iso2: "es", expr: "shocked", pos: "left", tag: "Seriously?!", acc: "none" }, { name: "Brazil", iso2: "br", expr: "smug", pos: "right", tag: "Like & Subscribe!", acc: "none" }], kw: ["true", "subscribe"] },
    ],
  },
  {
    topic_title: "Napoleon's 1815 Waterloo Gamble",
    topic_category: "Famous Historical Battles",
    era_year: 1815,
    is_historical: true,
    era_label: "c. 1815 Napoleonic Era",
    music_mood: "dramatic",
    wiki_slug: "Battle_of_Waterloo",
    lat: 50.68, lon: 4.41,
    characters: [
      { name: "France", iso2: "fr", accessory: "beret" },
      { name: "United Kingdom", iso2: "gb", accessory: "tophat" },
      { name: "Germany", iso2: "de", accessory: "helmet" },
    ],
    fact_check_summary: "Napoleon fought British-Allied and Prussian armies at Waterloo on 18 June 1815 after escaping Elba.",
    beats: [
      { stype: "battle_clash", text: "In June 1815, Napoleon escaped Elba and marched France straight into a final clash!", sfx: "cannon", zoom: 3.3, zt: 4.2, lat: 50.4, lon: 4.2, focus: ["France", "United Kingdom"], markers: [{ label: "Waterloo", lat: 50.68, lon: 4.41, kind: "battle" }], route: { fl: 48.85, fo: 2.35, tl: 50.68, to: 4.41, style: "battle" }, actors: [{ name: "France", iso2: "fr", expr: "angry", pos: "left", tag: "I'm BACK!", acc: "beret" }, { name: "United Kingdom", iso2: "gb", expr: "heroic", pos: "right", tag: "Hold the ridge!", acc: "tophat" }], kw: ["1815", "clash"] },
      { stype: "hybrid_map_balls", text: "Overnight rain soaked the ground in mud, delaying Napoleon's cannons for crucial morning hours.", sfx: "whoosh", zoom: 4.0, zt: 5.0, lat: 50.68, lon: 4.41, focus: ["France"], markers: [{ label: "Muddy Ridge", lat: 50.68, lon: 4.41, kind: "battle" }], actors: [{ name: "France", iso2: "fr", expr: "worried", pos: "left", tag: "Too much mud!", acc: "beret" }, { name: "United Kingdom", iso2: "gb", expr: "smug", pos: "right", tag: "Steady lads!", acc: "tophat" }], kw: ["rain", "cannons"] },
      { stype: "battle_clash", text: "Then Prussia arrived on France's flank — sealing Europe's borders for decades!", sfx: "cannon", zoom: 3.6, zt: 4.5, lat: 50.7, lon: 4.7, focus: ["Prussia", "France"], markers: [{ label: "Prussian Flank", lat: 50.72, lon: 4.62, kind: "battle" }], actors: [{ name: "Germany", iso2: "de", expr: "heroic", pos: "left", tag: "Flank strike!", acc: "helmet" }, { name: "France", iso2: "fr", expr: "shocked", pos: "right", tag: "Non!", acc: "beret" }], kw: ["Prussia", "borders"] },
      { stype: "hybrid_map_balls", text: "That's real 1815 history — smash like and subscribe for the next battle map!", sfx: "sparkle", zoom: 2.6, zt: 3.2, lat: 48.5, lon: 6.0, focus: ["France", "United Kingdom"], markers: [{ label: "Vienna 1815", lat: 48.2, lon: 16.37, kind: "landmark" }], actors: [{ name: "United Kingdom", iso2: "gb", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "tophat" }, { name: "France", iso2: "fr", expr: "sad", pos: "right", tag: "Next time!", acc: "beret" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "The 1453 Siege of Constantinople",
    topic_category: "Historical Events",
    era_year: 1453,
    is_historical: true,
    era_label: "c. 1453 Late Medieval",
    music_mood: "dramatic",
    wiki_slug: "Fall_of_Constantinople",
    lat: 41.01, lon: 28.97,
    characters: [
      { name: "Ottoman Empire", iso2: "empire_ottoman", accessory: "none" },
      { name: "Byzantine Empire", iso2: "empire_byzantine", accessory: "crown" },
    ],
    fact_check_summary: "In May 1453, Ottoman Sultan Mehmed II hauled ships overland and breached Constantinople with siege cannons.",
    beats: [
      { stype: "battle_clash", text: "For 1,000 years, Constantinople's triple walls stopped every invading empire!", sfx: "cannon", zoom: 3.6, zt: 4.5, lat: 41.01, lon: 28.97, focus: ["Ottoman Empire"], markers: [{ label: "Constantinople", lat: 41.01, lon: 28.97, kind: "battle" }], route: { fl: 41.67, fo: 26.55, tl: 41.01, to: 28.97, style: "battle" }, actors: [{ name: "Ottoman Empire", iso2: "empire_ottoman", expr: "angry", pos: "left", tag: "Watch me!", acc: "none" }, { name: "Byzantine Empire", iso2: "empire_byzantine", expr: "smug", pos: "right", tag: "Unbreakable!", acc: "crown" }], kw: ["1,000", "walls"] },
      { stype: "hybrid_map_balls", text: "So Mehmed the Second greased wooden logs and dragged 70 warships straight over a hill!", sfx: "ping", zoom: 4.2, zt: 5.0, lat: 41.02, lon: 28.98, focus: ["Ottoman Empire"], markers: [{ label: "Golden Horn", lat: 41.03, lon: 28.95, kind: "battle" }], actors: [{ name: "Ottoman Empire", iso2: "empire_ottoman", expr: "heroic", pos: "left", tag: "Boats on land!", acc: "none" }, { name: "Byzantine Empire", iso2: "empire_byzantine", expr: "shocked", pos: "right", tag: "WAIT WHAT?!", acc: "crown" }], kw: ["70", "warships"] },
      { stype: "hybrid_map_balls", text: "Constantinople fell on May 29, 1453 — like and subscribe for more epic history!", sfx: "sparkle", zoom: 3.1, zt: 3.8, lat: 40.5, lon: 29.0, focus: ["Ottoman Empire"], markers: [{ label: "Bosphorus 1453", lat: 41.01, lon: 28.97, kind: "landmark" }], actors: [{ name: "Ottoman Empire", iso2: "empire_ottoman", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "none" }, { name: "Byzantine Empire", iso2: "empire_byzantine", expr: "sad", pos: "right", tag: "GG!", acc: "crown" }], kw: ["1453", "subscribe"] },
    ],
  },
  {
    topic_title: "Why Lesotho Is Trapped Inside South Africa",
    topic_category: "Geographical Mysteries",
    era_year: 2026,
    is_historical: false,
    era_label: "Modern Enclave Nation",
    music_mood: "educational",
    wiki_slug: "Lesotho",
    lat: -29.6, lon: 28.2,
    characters: [
      { name: "Lesotho", iso2: "ls", accessory: "none" },
      { name: "South Africa", iso2: "za", accessory: "none" },
    ],
    fact_check_summary: "Lesotho is an enclave completely surrounded by South Africa and entirely above 1,400 meters elevation.",
    beats: [
      { stype: "hybrid_map_balls", text: "Only three nations are trapped inside a single neighbor — and Lesotho is the biggest!", sfx: "ping", zoom: 3.4, zt: 4.4, lat: -29.6, lon: 28.2, focus: ["Lesotho", "South Africa"], markers: [{ label: "Maseru", lat: -29.31, lon: 27.48, kind: "landmark" }], actors: [{ name: "Lesotho", iso2: "ls", expr: "heroic", pos: "left", tag: "Sky kingdom!", acc: "none" }, { name: "South Africa", iso2: "za", expr: "happy", pos: "right", tag: "Right inside me!", acc: "none" }], kw: ["trapped", "Lesotho"] },
      { stype: "animated_map", text: "Its lowest point sits above 1,400 meters in the Maloti Mountains!", sfx: "whoosh", zoom: 4.0, zt: 5.0, lat: -29.6, lon: 28.2, focus: ["Lesotho"], markers: [{ label: "Lowest: 1,400m!", lat: -30.1, lon: 27.4, kind: "landmark" }], actors: [{ name: "Lesotho", iso2: "ls", expr: "smug", pos: "center", tag: "Above the clouds!", acc: "none" }], kw: ["1,400", "Mountains"] },
      { stype: "hybrid_map_balls", text: "Verified geography — hit like and subscribe for the next Countryballs map!", sfx: "sparkle", zoom: 3.2, zt: 3.9, lat: -29.6, lon: 28.2, focus: ["Lesotho", "South Africa"], markers: [{ label: "Lesotho Enclave", lat: -29.6, lon: 28.2, kind: "landmark" }], actors: [{ name: "Lesotho", iso2: "ls", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "none" }, { name: "South Africa", iso2: "za", expr: "happy", pos: "right", tag: "See you next!", acc: "none" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "How Japan's Samurai Chose Left-Side Driving",
    topic_category: "Interesting Cultural Differences",
    era_year: 1872,
    is_historical: true,
    era_label: "c. 1872 Meiji Era",
    music_mood: "educational",
    wiki_slug: "Left-_and_right-hand_traffic",
    lat: 35.68, lon: 139.76,
    characters: [
      { name: "Japan", iso2: "jp", accessory: "none" },
      { name: "United Kingdom", iso2: "gb", accessory: "monocle" },
      { name: "United States", iso2: "us", accessory: "sunglasses" },
    ],
    fact_check_summary: "Samurai wore swords on their left hip and walked left; British engineers reinforced left-hand rail in 1872.",
    beats: [
      { stype: "hybrid_map_balls", text: "Why does Japan drive on the left while America drives on the right?", sfx: "pop", zoom: 3.5, zt: 4.3, lat: 36.0, lon: 138.2, focus: ["Japan"], markers: [{ label: "Tokyo", lat: 35.68, lon: 139.76, kind: "landmark" }], actors: [{ name: "United States", iso2: "us", expr: "curious", pos: "left", tag: "Why left?!", acc: "sunglasses" }, { name: "Japan", iso2: "jp", expr: "smug", pos: "right", tag: "Samurai rules!", acc: "none" }], kw: ["Japan", "left"] },
      { stype: "hybrid_map_balls", text: "Samurai wore swords on their left hip — walking left kept scabbards from clashing!", sfx: "ping", zoom: 4.1, zt: 5.0, lat: 35.3, lon: 137.8, focus: ["Japan"], markers: [{ label: "Tokaido Road", lat: 35.01, lon: 135.76, kind: "landmark" }], route: { fl: 35.01, fo: 135.76, tl: 35.68, to: 139.76, style: "trade" }, actors: [{ name: "Japan", iso2: "jp", expr: "heroic", pos: "left", tag: "No duels!", acc: "none" }, { name: "United Kingdom", iso2: "gb", expr: "happy", pos: "right", tag: "Keep left!", acc: "monocle" }], kw: ["Samurai", "swords"] },
      { stype: "hybrid_map_balls", text: "In 1872 British engineers locked left-hand rail in Tokyo — like and subscribe!", sfx: "sparkle", zoom: 3.5, zt: 4.2, lat: 35.6, lon: 139.6, focus: ["Japan"], markers: [{ label: "1872 Railway", lat: 35.44, lon: 139.63, kind: "landmark" }], actors: [{ name: "Japan", iso2: "jp", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "none" }, { name: "United States", iso2: "us", expr: "happy", pos: "right", tag: "Respect!", acc: "sunglasses" }], kw: ["1872", "subscribe"] },
    ],
  },
  {
    topic_title: "The 1494 Line That Split South America",
    topic_category: "Country Rivalries",
    era_year: 1494,
    is_historical: true,
    era_label: "c. 1494 Treaty of Tordesillas",
    music_mood: "dramatic",
    wiki_slug: "Treaty_of_Tordesillas",
    lat: -12.0, lon: -44.0,
    characters: [
      { name: "Portugal", iso2: "pt", accessory: "crown" },
      { name: "Spain", iso2: "es", accessory: "crown" },
      { name: "Brazil", iso2: "br", accessory: "none" },
    ],
    fact_check_summary: "Spain and Portugal signed the Treaty of Tordesillas in 1494, explaining why Brazil speaks Portuguese.",
    beats: [
      { stype: "hybrid_map_balls", text: "Ever wonder why giant Brazil speaks Portuguese instead of Spanish?", sfx: "ping", zoom: 2.3, zt: 3.2, lat: -14.0, lon: -51.0, focus: ["Brazil"], markers: [{ label: "Brazil", lat: -15.8, lon: -47.9, kind: "landmark" }], actors: [{ name: "Brazil", iso2: "br", expr: "smug", pos: "left", tag: "Portuguese!", acc: "none" }, { name: "Spain", iso2: "es", expr: "suspicious", pos: "right", tag: "Wait a sec...", acc: "crown" }], kw: ["Brazil", "Portuguese"] },
      { stype: "battle_clash", text: "In 1494 Spain and Portugal drew a literal line across the Atlantic — slicing right into Brazil!", sfx: "cannon", zoom: 2.1, zt: 3.0, lat: 12.0, lon: -36.0, focus: ["Portugal", "Spain"], markers: [{ label: "Tordesillas 1494", lat: 41.5, lon: -5.0, kind: "battle" }], route: { fl: 38.7, fo: -9.1, tl: -8.0, to: -35.0, style: "battle" }, actors: [{ name: "Portugal", iso2: "pt", expr: "smug", pos: "left", tag: "East is mine!", acc: "crown" }, { name: "Spain", iso2: "es", expr: "angry", pos: "right", tag: "West is mine!", acc: "crown" }], kw: ["1494", "Atlantic"] },
      { stype: "hybrid_map_balls", text: "One pen stroke shaped 200M+ speakers — like and subscribe for more map stories!", sfx: "sparkle", zoom: 2.5, zt: 3.1, lat: -12.0, lon: -46.0, focus: ["Brazil"], markers: [{ label: "200M+ Speakers", lat: -15.8, lon: -47.9, kind: "landmark" }], actors: [{ name: "Brazil", iso2: "br", expr: "happy", pos: "center", tag: "Like & Subscribe!", acc: "none" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "Why The Roman Empire Built Unbreakable Concrete",
    topic_category: "Ancient Civilizations",
    era_year: 100,
    is_historical: true,
    era_label: "c. 100 CE Roman Empire",
    music_mood: "cinematic",
    wiki_slug: "Roman_concrete",
    lat: 41.9, lon: 12.48,
    characters: [
      { name: "Roman Empire", iso2: "empire_roman", accessory: "crown" },
      { name: "Italy", iso2: "it", accessory: "sunglasses" },
    ],
    fact_check_summary: "Roman volcanic ash and hot-mixed quicklime concrete self-heals cracks when exposed to water.",
    beats: [
      { stype: "hybrid_map_balls", text: "Rome's 2,000-year-old Pantheon dome still stands — without any steel rebar!", sfx: "sparkle", zoom: 3.3, zt: 4.3, lat: 41.9, lon: 12.5, focus: ["Roman Empire"], markers: [{ label: "Rome (Pantheon)", lat: 41.9, lon: 12.48, kind: "landmark" }], actors: [{ name: "Roman Empire", iso2: "empire_roman", expr: "smug", pos: "left", tag: "Built to last!", acc: "crown" }, { name: "Italy", iso2: "it", expr: "shocked", pos: "right", tag: "2,000 years?!", acc: "sunglasses" }], kw: ["2,000", "Pantheon"] },
      { stype: "animated_map", text: "Hot-mixed quicklime and volcanic ash from Vesuvius literally heal cracks whenever rain hits!", sfx: "whoosh", zoom: 3.9, zt: 4.9, lat: 41.3, lon: 13.3, focus: ["Roman Empire"], markers: [{ label: "Pozzuoli Ash", lat: 40.82, lon: 14.12, kind: "landmark" }], route: { fl: 40.82, fo: 14.12, tl: 41.9, to: 12.48, style: "trade" }, actors: [{ name: "Roman Empire", iso2: "empire_roman", expr: "heroic", pos: "center", tag: "Self-healing!", acc: "crown" }], kw: ["quicklime", "Vesuvius"] },
      { stype: "hybrid_map_balls", text: "Even sea walls grew stronger with waves — hit like and subscribe for more ancient truths!", sfx: "sparkle", zoom: 3.0, zt: 3.7, lat: 41.9, lon: 12.5, focus: ["Roman Empire"], markers: [{ label: "Ostia Harbor", lat: 41.75, lon: 12.28, kind: "landmark" }], actors: [{ name: "Roman Empire", iso2: "empire_roman", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "crown" }, { name: "Italy", iso2: "it", expr: "happy", pos: "right", tag: "Bravo!", acc: "sunglasses" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "How India & Bangladesh Solved 162 Enclaves",
    topic_category: "Border Disputes",
    era_year: 2015,
    is_historical: false,
    era_label: "2015 Land Boundary Agreement",
    music_mood: "cinematic",
    wiki_slug: "India–Bangladesh_enclaves",
    lat: 26.32, lon: 89.45,
    characters: [
      { name: "India", iso2: "in", accessory: "none" },
      { name: "Bangladesh", iso2: "bd", accessory: "none" },
    ],
    fact_check_summary: "In 2015, India and Bangladesh peacefully swapped 111 Indian and 51 Bangladeshi enclaves.",
    beats: [
      { stype: "hybrid_map_balls", tone: "excited", text: "Wait a second! 162 pockets of India and Bangladesh were trapped inside each other for 70 years!", sfx: "ping", zoom: 3.6, zt: 4.6, lat: 26.3, lon: 89.2, focus: ["India", "Bangladesh"], markers: [{ label: "Cooch Behar", lat: 26.32, lon: 89.45, kind: "landmark" }], actors: [{ name: "India", iso2: "in", expr: "angry", pos: "left", tag: "162 pockets?!", acc: "none" }, { name: "Bangladesh", iso2: "bd", expr: "shocked", pos: "right", tag: "Maze border!", acc: "none" }], kw: ["162", "India"] },
      { stype: "hybrid_map_balls", tone: "funny", text: "At midnight in 2015, they swapped every enclave peacefully — and laughed all the way! Hit like and subscribe!", sfx: "sparkle", zoom: 3.3, zt: 4.1, lat: 25.2, lon: 89.5, focus: ["India", "Bangladesh"], markers: [{ label: "2015 Peace Swap", lat: 26.32, lon: 89.45, kind: "landmark" }], actors: [{ name: "India", iso2: "in", expr: "laughing", pos: "left", tag: "HAHA! Fixed!", acc: "none" }, { name: "Bangladesh", iso2: "bd", expr: "happy", pos: "right", tag: "Like & Subscribe!", acc: "none" }], kw: ["2015", "subscribe"] },
    ],
  },
  {
    topic_title: "How Australia Actually Lost a War to Emus",
    topic_category: "Funny Countryballs History",
    era_year: 1932,
    is_historical: true,
    era_label: "1932 Great Emu War",
    music_mood: "comedy",
    wiki_slug: "Emu_War",
    lat: -31.2, lon: 118.2,
    characters: [
      { name: "Australia", iso2: "au", accessory: "none" },
      { name: "New Zealand", iso2: "nz", accessory: "sunglasses" },
    ],
    fact_check_summary: "In 1932, Australian soldiers with Lewis machine guns failed to stop 20,000 emus in Western Australia.",
    beats: [
      { stype: "battle_clash", tone: "funny", text: "In 1932, Australia got SO angry at 20,000 giant emus eating wheat that they sent the army!", sfx: "cannon", zoom: 3.0, zt: 3.9, lat: -31.2, lon: 118.2, focus: ["Australia"], markers: [{ label: "Campion 1932", lat: -31.0, lon: 118.4, kind: "battle" }], actors: [{ name: "Australia", iso2: "au", expr: "angry", pos: "left", tag: "GET OUT BIRDS!", acc: "helmet" }, { name: "New Zealand", iso2: "nz", expr: "laughing", pos: "right", tag: "Haha seriously?!", acc: "sunglasses" }], kw: ["1932", "emus"] },
      { stype: "hybrid_map_balls", tone: "funny", text: "Haha! The emus split into guerrilla squads, dodged machine guns, and Australia retreated!", sfx: "ping", zoom: 3.4, zt: 4.3, lat: -31.5, lon: 119.0, focus: ["Australia"], markers: [{ label: "Emus Win!", lat: -31.2, lon: 118.2, kind: "battle" }], actors: [{ name: "Australia", iso2: "au", expr: "shocked", pos: "left", tag: "THEY FLANKED US!", acc: "helmet" }, { name: "New Zealand", iso2: "nz", expr: "laughing", pos: "right", tag: "LOL! 0 - 1 Birds!", acc: "sunglasses" }], kw: ["guerrilla", "retreated"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "100% real history! Smash like and subscribe if you laughed at Australia!", sfx: "sparkle", zoom: 2.5, zt: 3.2, lat: -26.0, lon: 134.0, focus: ["Australia", "New Zealand"], markers: [{ label: "Western Australia", lat: -31.2, lon: 118.2, kind: "landmark" }], actors: [{ name: "New Zealand", iso2: "nz", expr: "laughing", pos: "left", tag: "Like & Subscribe!", acc: "sunglasses" }, { name: "Australia", iso2: "au", expr: "angry", pos: "right", tag: "STOP LAUGHING!", acc: "none" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "How Liechtenstein Sent 80 Soldiers & Returned With 81",
    topic_category: "Unexpected Facts About Nations",
    era_year: 1866,
    is_historical: true,
    era_label: "1866 Austro-Prussian War",
    music_mood: "comedy",
    wiki_slug: "Liechtenstein",
    lat: 47.14, lon: 9.52,
    characters: [
      { name: "Liechtenstein", iso2: "li", accessory: "crown" },
      { name: "Austria", iso2: "at", accessory: "none" },
      { name: "Italy", iso2: "it", accessory: "none" },
    ],
    fact_check_summary: "In 1866, Liechtenstein deployed 80 men to guard the Tyrolean border and returned with 81 after befriending an Austrian liaison.",
    beats: [
      { stype: "hybrid_map_balls", tone: "excited", text: "In 1866, tiny Liechtenstein marched 80 soldiers off to war — and came back with 81!", sfx: "ping", zoom: 4.0, zt: 4.9, lat: 47.14, lon: 9.52, focus: ["Liechtenstein", "Austria"], markers: [{ label: "Vaduz 1866", lat: 47.14, lon: 9.52, kind: "landmark" }], actors: [{ name: "Liechtenstein", iso2: "li", expr: "heroic", pos: "left", tag: "80 strong!", acc: "helmet" }, { name: "Austria", iso2: "at", expr: "curious", pos: "right", tag: "Wait... how 81?", acc: "none" }], kw: ["1866", "81"] },
      { stype: "hybrid_map_balls", tone: "funny", text: "Zero battles happened! They drank wine in the Alps, made a new Austrian buddy, and went home laughing!", sfx: "sparkle", zoom: 3.6, zt: 4.4, lat: 46.5, lon: 10.6, focus: ["Liechtenstein", "Austria", "Italy"], markers: [{ label: "Tyrol Border", lat: 46.5, lon: 10.5, kind: "landmark" }], actors: [{ name: "Liechtenstein", iso2: "li", expr: "laughing", pos: "left", tag: "HAHA! +1 Friend!", acc: "crown" }, { name: "Italy", iso2: "it", expr: "laughing", pos: "right", tag: "Best war ever!", acc: "none" }], kw: ["wine", "laughing"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "Negative one casualties! Hit like and subscribe for more crazy history!", sfx: "sparkle", zoom: 3.2, zt: 3.8, lat: 47.14, lon: 9.52, focus: ["Liechtenstein"], markers: [{ label: "100% Real", lat: 47.14, lon: 9.52, kind: "landmark" }], actors: [{ name: "Liechtenstein", iso2: "li", expr: "happy", pos: "center", tag: "Like & Subscribe!", acc: "crown" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "The 50-Year Whisky War Between Canada & Denmark",
    topic_category: "Country Rivalries",
    era_year: 2022,
    is_historical: false,
    era_label: "Hans Island Border Dispute",
    music_mood: "comedy",
    wiki_slug: "Whisky_War",
    lat: 80.82, lon: -66.46,
    characters: [
      { name: "Canada", iso2: "ca", accessory: "none" },
      { name: "Denmark", iso2: "dk", accessory: "none" },
    ],
    fact_check_summary: "Canada and Denmark peacefully disputed Hans Island for decades by leaving Canadian whisky and Danish schnapps for each other.",
    beats: [
      { stype: "battle_clash", tone: "angry", text: "For 50 years, Canada and Denmark fought a furious territorial war over one tiny Arctic rock!", sfx: "cannon", zoom: 2.8, zt: 3.6, lat: 76.0, lon: -65.0, focus: ["Canada", "Greenland"], markers: [{ label: "Hans Island", lat: 80.82, lon: -66.46, kind: "battle" }], actors: [{ name: "Canada", iso2: "ca", expr: "angry", pos: "left", tag: "MY ROCK!", acc: "none" }, { name: "Denmark", iso2: "dk", expr: "angry", pos: "right", tag: "NO, MINE!", acc: "none" }], kw: ["50", "Arctic"] },
      { stype: "hybrid_map_balls", tone: "funny", text: "Haha! Instead of bullets, soldiers planted their flag and left a bottle of whisky or schnapps!", sfx: "ping", zoom: 3.5, zt: 4.3, lat: 80.82, lon: -66.46, focus: ["Canada", "Greenland"], markers: [{ label: "Free Drinks!", lat: 80.82, lon: -66.46, kind: "landmark" }], actors: [{ name: "Canada", iso2: "ca", expr: "laughing", pos: "left", tag: "Take some whisky!", acc: "none" }, { name: "Denmark", iso2: "dk", expr: "smug", pos: "right", tag: "Cheers neighbor!", acc: "none" }], kw: ["whisky", "schnapps"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "In 2022 they split it 50-50 — giving Canada a border with Europe! Like and subscribe!", sfx: "sparkle", zoom: 2.4, zt: 3.2, lat: 72.0, lon: -55.0, focus: ["Canada", "Greenland"], markers: [{ label: "2022 Peace Deal", lat: 80.82, lon: -66.46, kind: "landmark" }], actors: [{ name: "Canada", iso2: "ca", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "none" }, { name: "Denmark", iso2: "dk", expr: "laughing", pos: "right", tag: "HAHA! GG!", acc: "none" }], kw: ["2022", "subscribe"] },
    ],
  },
  {
    topic_title: "How The Netherlands Stole Land From The Ocean",
    topic_category: "Geographical Mysteries",
    era_year: 2026,
    is_historical: false,
    era_label: "Modern Engineering Marvel",
    music_mood: "educational",
    wiki_slug: "Flevoland",
    lat: 52.52, lon: 5.5,
    characters: [
      { name: "Netherlands", iso2: "nl", accessory: "none" },
      { name: "Germany", iso2: "de", accessory: "none" },
    ],
    fact_check_summary: "The Netherlands reclaimed the entire 12th province of Flevoland from the sea using dikes and pumping stations.",
    beats: [
      { stype: "hybrid_map_balls", tone: "angry", text: "When the North Sea kept flooding the Dutch, the Netherlands got angry and yelled: 'Fine, I'll delete the ocean!'", sfx: "cannon", zoom: 4.1, zt: 5.0, lat: 52.5, lon: 5.4, focus: ["Netherlands"], markers: [{ label: "Flevoland", lat: 52.52, lon: 5.5, kind: "landmark" }], actors: [{ name: "Netherlands", iso2: "nl", expr: "angry", pos: "left", tag: "BACK OFF SEA!", acc: "none" }, { name: "Germany", iso2: "de", expr: "shocked", pos: "right", tag: "Wait WHAT?!", acc: "none" }], kw: ["delete", "ocean"] },
      { stype: "animated_map", tone: "funny", text: "They built giant dikes, pumped out an entire sea, and created a brand new province called Flevoland!", sfx: "whoosh", zoom: 4.6, zt: 5.4, lat: 52.52, lon: 5.5, focus: ["Netherlands"], markers: [{ label: "Free Real Estate!", lat: 52.52, lon: 5.5, kind: "landmark" }], actors: [{ name: "Netherlands", iso2: "nl", expr: "laughing", pos: "center", tag: "HAHA! Free land!", acc: "sunglasses" }], kw: ["Flevoland", "province"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "God created the Earth, but the Dutch built the Netherlands — hit like and subscribe!", sfx: "sparkle", zoom: 3.6, zt: 4.3, lat: 52.3, lon: 5.2, focus: ["Netherlands", "Germany"], markers: [{ label: "12th Province", lat: 52.52, lon: 5.5, kind: "landmark" }], actors: [{ name: "Netherlands", iso2: "nl", expr: "smug", pos: "left", tag: "Like & Subscribe!", acc: "sunglasses" }, { name: "Germany", iso2: "de", expr: "happy", pos: "right", tag: "Respect!", acc: "none" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "Why Switzerland Wired Every Bridge to Explode",
    topic_category: "Unexpected Facts About Nations",
    era_year: 2014,
    is_historical: false,
    era_label: "Cold War Fortress Strategy",
    music_mood: "dramatic",
    wiki_slug: "National_Redoubt_(Switzerland)",
    lat: 46.8, lon: 8.2,
    characters: [
      { name: "Switzerland", iso2: "ch", accessory: "sunglasses" },
      { name: "France", iso2: "fr", accessory: "beret" },
    ],
    fact_check_summary: "Until 2014, Switzerland kept demolition charges inside over 3,000 bridges, tunnels, and mountain roads to deter invasion.",
    beats: [
      { stype: "hybrid_map_balls", tone: "excited", text: "Everyone thinks Switzerland is peaceful — until you see what they hid inside 3,000 bridges!", sfx: "ping", zoom: 4.2, zt: 5.0, lat: 46.8, lon: 8.2, focus: ["Switzerland"], markers: [{ label: "3,000+ Traps", lat: 46.8, lon: 8.2, kind: "battle" }], actors: [{ name: "Switzerland", iso2: "ch", expr: "smug", pos: "left", tag: "Don't invade me.", acc: "sunglasses" }, { name: "France", iso2: "fr", expr: "shocked", pos: "right", tag: "Wait why?!", acc: "beret" }], kw: ["Switzerland", "3,000"] },
      { stype: "battle_clash", tone: "funny", text: "They packed mountain tunnels with explosives AND built fake houses hiding giant artillery cannons! Haha!", sfx: "cannon", zoom: 4.6, zt: 5.3, lat: 46.6, lon: 8.5, focus: ["Switzerland"], markers: [{ label: "Fake Chalets!", lat: 46.6, lon: 8.5, kind: "battle" }], actors: [{ name: "Switzerland", iso2: "ch", expr: "laughing", pos: "left", tag: "HAHA! Surprise!", acc: "sunglasses" }, { name: "France", iso2: "fr", expr: "worried", pos: "right", tag: "I'm staying home!", acc: "beret" }], kw: ["explosives", "cannons"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "Neutrality with teeth! Hit like and subscribe for more wild Countryballs secrets!", sfx: "sparkle", zoom: 3.6, zt: 4.2, lat: 46.8, lon: 8.2, focus: ["Switzerland"], markers: [{ label: "Alps Fortress", lat: 46.8, lon: 8.2, kind: "landmark" }], actors: [{ name: "Switzerland", iso2: "ch", expr: "happy", pos: "center", tag: "Like & Subscribe!", acc: "sunglasses" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "Why Landlocked Mongolia Has a Navy",
    topic_category: "Interesting Cultural Differences",
    era_year: 2026,
    is_historical: false,
    era_label: "Modern Landlocked Navy",
    music_mood: "comedy",
    wiki_slug: "Mongolian_Armed_Forces",
    lat: 51.0, lon: 100.4,
    characters: [
      { name: "Mongolia", iso2: "mn", accessory: "none" },
      { name: "Russia", iso2: "ru", accessory: "none" },
    ],
    fact_check_summary: "Landlocked Mongolia historically operated a tiny 7-man tugboat navy on Lake Khovsgol.",
    beats: [
      { stype: "hybrid_map_balls", tone: "funny", text: "Mongolia is surrounded by land for 1,000 kilometers — yet they proudly brag about their NAVY! Haha!", sfx: "ping", zoom: 2.8, zt: 3.6, lat: 47.0, lon: 104.0, focus: ["Mongolia", "Russia"], markers: [{ label: "Zero Ocean!", lat: 47.9, lon: 106.9, kind: "landmark" }], actors: [{ name: "Mongolia", iso2: "mn", expr: "heroic", pos: "left", tag: "FEAR MY FLEET!", acc: "none" }, { name: "Russia", iso2: "ru", expr: "laughing", pos: "right", tag: "HAHA! WHERE?!", acc: "none" }], kw: ["Mongolia", "NAVY"] },
      { stype: "animated_map", tone: "funny", text: "It was ONE Soviet tugboat on Lake Khovsgol with seven sailors — and only ONE of them could swim!", sfx: "whoosh", zoom: 4.0, zt: 4.8, lat: 51.0, lon: 100.4, focus: ["Mongolia"], markers: [{ label: "1 Tugboat!", lat: 51.0, lon: 100.4, kind: "landmark" }], actors: [{ name: "Mongolia", iso2: "mn", expr: "smug", pos: "left", tag: "Still counts!", acc: "none" }, { name: "Russia", iso2: "ru", expr: "laughing", pos: "right", tag: "LOL! 7 sailors!", acc: "none" }], kw: ["tugboat", "swim"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "Undefeated on Lake Khovsgol! Smash like and subscribe for more funny map facts!", sfx: "sparkle", zoom: 3.0, zt: 3.7, lat: 48.0, lon: 103.0, focus: ["Mongolia"], markers: [{ label: "Lake Khovsgol", lat: 51.0, lon: 100.4, kind: "landmark" }], actors: [{ name: "Mongolia", iso2: "mn", expr: "laughing", pos: "center", tag: "Like & Subscribe!", acc: "none" }], kw: ["like", "subscribe"] },
    ],
  },
  {
    topic_title: "The 1859 Pig War That Almost Started a Real War",
    topic_category: "Border Disputes",
    era_year: 1859,
    is_historical: true,
    era_label: "1859 San Juan Island Crisis",
    music_mood: "dramatic",
    wiki_slug: "Pig_War_(1859)",
    lat: 48.53, lon: -123.08,
    characters: [
      { name: "United States", iso2: "us", accessory: "sunglasses" },
      { name: "United Kingdom", iso2: "gb", accessory: "tophat" },
    ],
    fact_check_summary: "In 1859, an American farmer shot a British pig on San Juan Island, sparking a military standoff with zero human casualties.",
    beats: [
      { stype: "battle_clash", tone: "angry", text: "In 1859, an angry American farmer shot a British pig eating his potatoes — and BOTH empires sent warships!", sfx: "cannon", zoom: 4.0, zt: 4.9, lat: 48.53, lon: -123.08, focus: ["United States", "Canada"], markers: [{ label: "San Juan Island", lat: 48.53, lon: -123.08, kind: "battle" }], actors: [{ name: "United States", iso2: "us", expr: "angry", pos: "left", tag: "MY POTATOES!", acc: "sunglasses" }, { name: "United Kingdom", iso2: "gb", expr: "angry", pos: "right", tag: "YOU SHOT MY PIG!", acc: "tophat" }], kw: ["1859", "pig"] },
      { stype: "hybrid_map_balls", tone: "funny", text: "Over 2,000 soldiers glared at each other, screamed insults, and the ONLY casualty in the entire war was that pig! Haha!", sfx: "ping", zoom: 4.3, zt: 5.1, lat: 48.53, lon: -123.08, focus: ["United States"], markers: [{ label: "0 Human Losses", lat: 48.53, lon: -123.08, kind: "landmark" }], actors: [{ name: "United States", iso2: "us", expr: "laughing", pos: "left", tag: "HAHA! Sorry!", acc: "sunglasses" }, { name: "United Kingdom", iso2: "gb", expr: "smug", pos: "right", tag: "Spot of tea?", acc: "tophat" }], kw: ["casualty", "pig"] },
      { stype: "hybrid_map_balls", tone: "excited", text: "Yes, the Pig War is 100% real! Like and subscribe for the next Countryballs battle!", sfx: "sparkle", zoom: 3.4, zt: 4.0, lat: 48.53, lon: -123.08, focus: ["United States", "Canada"], markers: [{ label: "Peaceful 1872", lat: 48.53, lon: -123.08, kind: "landmark" }], actors: [{ name: "United States", iso2: "us", expr: "happy", pos: "left", tag: "Like & Subscribe!", acc: "sunglasses" }, { name: "United Kingdom", iso2: "gb", expr: "happy", pos: "right", tag: "Cheerio!", acc: "tophat" }], kw: ["like", "subscribe"] },
    ],
  },
];

const WIKI_SEEDS = [
  ["Panama_Canal", "pa", "Panama", "us", "United States", 1914, true, 9.0, -79.5],
  ["Suez_Canal", "eg", "Egypt", "gb", "United Kingdom", 1880, true, 30.5, 32.3],
  ["Battle_of_Marathon", "gr", "Greece", "ir", "Iran", -500, true, 38.15, 23.96],
  ["Great_Wall_of_China", "cn", "China", "mn", "Mongolia", 1492, true, 40.43, 116.57],
  ["Berlin_Wall", "de", "Germany", "ru", "Russia", 1960, true, 52.51, 13.38],
  ["Alaska_Purchase", "us", "United States", "ru", "Russia", 1880, true, 61.2, -149.9],
  ["Singapore", "sg", "Singapore", "my", "Malaysia", 1965, false, 1.35, 103.8],
  ["Machu_Picchu", "pe", "Peru", "es", "Spain", 1492, true, -13.16, -72.54],
  ["Gibraltar", "gb", "United Kingdom", "es", "Spain", 2026, false, 36.14, -5.35],
  ["Taj_Mahal", "in", "India", "gb", "United Kingdom", 1650, true, 27.17, 78.04],
  ["Angkor_Wat", "kh", "Cambodia", "th", "Thailand", 1100, true, 13.41, 103.86],
  ["Battle_of_Trafalgar", "gb", "United Kingdom", "fr", "France", 1815, true, 36.18, -6.03],
  ["Kaliningrad_Oblast", "ru", "Russia", "pl", "Poland", 2026, false, 54.71, 20.51],
  ["Korean_Demilitarized_Zone", "kr", "South Korea", "kp", "North Korea", 1960, true, 37.95, 126.67],
  ["Diomede_Islands", "us", "United States", "ru", "Russia", 2026, false, 65.76, -168.95],
  ["Point_Roberts,_Washington", "us", "United States", "ca", "Canada", 2026, false, 48.98, -123.06],
  ["Baarle-Hertog", "be", "Belgium", "nl", "Netherlands", 2026, false, 51.44, 4.93],
  ["Vatican_City", "va", "Vatican City", "it", "Italy", 1929, false, 41.90, 12.45],
  ["San_Marino", "sm", "San Marino", "it", "Italy", 1815, false, 43.94, 12.45],
  ["Trans-Siberian_Railway", "ru", "Russia", "cn", "China", 1914, true, 56.0, 92.8],
  ["Louisiana_Purchase", "us", "United States", "fr", "France", 1803, true, 38.6, -90.2],
  ["Battle_of_Thermopylae", "gr", "Greece", "ir", "Iran", -500, true, 38.79, 22.53],
  ["Maginot_Line", "fr", "France", "de", "Germany", 1938, true, 49.0, 7.5],
  ["Silk_Road", "cn", "China", "tr", "Turkey", 1000, true, 39.65, 66.96],
  ["Viking_expansion", "no", "Norway", "gb", "United Kingdom", 1000, true, 60.4, 5.3],
  ["Bering_Strait", "ru", "Russia", "us", "United States", 2026, false, 65.7, -168.5],
  ["Strait_of_Hormuz", "ir", "Iran", "om", "Oman", 2026, false, 26.56, 56.25],
  ["Strait_of_Malacca", "my", "Malaysia", "id", "Indonesia", 2026, false, 2.5, 101.2],
  ["Iceland", "is", "Iceland", "gb", "United Kingdom", 1975, true, 64.15, -21.94],
  ["Bir_Tawil", "eg", "Egypt", "sd", "Sudan", 2026, false, 21.87, 33.74],
  ["Andorra", "ad", "Andorra", "fr", "France", 2026, false, 42.5, 1.5],
  ["Monaco", "mc", "Monaco", "fr", "France", 2026, false, 43.73, 7.42],
  ["Krakatoa", "id", "Indonesia", "au", "Australia", 1883, true, -6.10, 105.42],
  ["Chernobyl_disaster", "ua", "Ukraine", "ru", "Russia", 1986, true, 51.39, 30.09],
  ["Mount_Everest", "np", "Nepal", "cn", "China", 2026, false, 27.98, 86.92],
  ["Normandy_landings", "us", "United States", "de", "Germany", 1945, true, 49.36, -0.87],
];

const MALE_VOICES = [
  "en-US-GuyNeural",
  "en-US-AndrewNeural",
  "en-US-BrianNeural",
  "en-GB-RyanNeural",
  "en-AU-WilliamNeural",
];

const ATLAS_TINTS = [
  "rgba(134, 239, 172, 0.34)",
  "rgba(253, 224, 71, 0.34)",
  "rgba(253, 186, 116, 0.34)",
  "rgba(147, 197, 253, 0.34)",
  "rgba(249, 168, 212, 0.34)",
  "rgba(196, 181, 253, 0.34)",
  "rgba(165, 243, 252, 0.34)",
  "rgba(254, 202, 202, 0.34)",
];

const MAP_COUNTRYBALL_ANCHORS = [
  ["gb", 53.6, -2.2, "tophat", "smug"],
  ["fr", 46.6, 2.3, "beret", "curious"],
  ["de", 51.2, 10.4, "none", "serious"],
  ["es", 40.2, -3.7, "none", "happy"],
  ["pt", 39.5, -8.2, "none", "smug"],
  ["it", 42.8, 12.6, "none", "curious"],
  ["ch", 46.8, 8.2, "sunglasses", "smug"],
  ["at", 47.6, 14.3, "none", "curious"],
  ["pl", 52.1, 19.4, "none", "shocked"],
  ["ua", 49.0, 31.4, "none", "heroic"],
  ["ru", 57.5, 42.0, "none", "angry"],
  ["se", 62.0, 15.0, "none", "happy"],
  ["no", 61.5, 9.0, "none", "smug"],
  ["fi", 62.5, 26.0, "none", "serious"],
  ["dk", 56.0, 10.0, "none", "happy"],
  ["nl", 52.2, 5.3, "none", "smug"],
  ["be", 50.6, 4.5, "none", "curious"],
  ["gr", 39.2, 22.0, "none", "heroic"],
  ["tr", 39.0, 35.2, "none", "angry"],
  ["ro", 45.9, 25.0, "none", "curious"],
  ["ir", 32.4, 53.7, "none", "serious"],
  ["sa", 24.0, 45.0, "none", "smug"],
  ["eg", 26.8, 30.8, "none", "curious"],
  ["ma", 31.8, -7.0, "none", "happy"],
  ["dz", 28.0, 2.5, "none", "serious"],
  ["za", -29.0, 24.0, "none", "happy"],
  ["ng", 9.0, 8.0, "none", "happy"],
  ["ke", 0.5, 37.9, "none", "heroic"],
  ["in", 22.5, 79.0, "none", "happy"],
  ["pk", 30.3, 69.3, "none", "serious"],
  ["bd", 23.7, 90.3, "none", "happy"],
  ["cn", 35.0, 104.0, "none", "smug"],
  ["mn", 46.8, 103.8, "none", "heroic"],
  ["jp", 36.2, 138.2, "none", "happy"],
  ["kr", 36.5, 127.8, "none", "heroic"],
  ["th", 15.5, 101.0, "none", "happy"],
  ["vn", 16.0, 107.8, "none", "heroic"],
  ["id", -2.0, 114.0, "none", "happy"],
  ["au", -25.0, 134.0, "none", "laughing"],
  ["nz", -41.5, 172.5, "none", "laughing"],
  ["us", 39.5, -98.5, "sunglasses", "smug"],
  ["ca", 56.0, -106.0, "none", "happy"],
  ["mx", 23.6, -102.5, "none", "happy"],
  ["br", -12.0, -51.0, "none", "laughing"],
  ["ar", -34.0, -64.0, "none", "smug"],
  ["co", 4.5, -74.0, "none", "happy"],
  ["pe", -10.0, -76.0, "none", "curious"],
  ["cl", -33.0, -71.0, "none", "heroic"],
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// --- Topic History Persistence ---
function getUsedTopics() {
  try { return JSON.parse(localStorage.getItem("cw_topic_history") || "[]"); } catch { return []; }
}
function recordUsedTopic(title) {
  const list = getUsedTopics();
  list.unshift(title.toLowerCase().trim());
  try { localStorage.setItem("cw_topic_history", JSON.stringify(list.slice(0, 200))); } catch {}
}

// --- IndexedDB Video Project Storage ---
function openDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open("cw_studio_db", 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("projects")) {
        db.createObjectStore("projects", { keyPath: "id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function idbListProjects() {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction("projects", "readonly");
    const req = tx.objectStore("projects").getAll();
    req.onsuccess = () => {
      const rows = (req.result || []).sort((a, b) => (b.created_at || "").localeCompare(a.created_at || ""));
      resolve(rows);
    };
    req.onerror = () => reject(req.error);
  });
}

export async function idbSaveProject(project) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction("projects", "readwrite");
    tx.objectStore("projects").put(project);
    tx.oncomplete = () => resolve(project);
    tx.onerror = () => reject(tx.error);
  });
}

export async function idbDeleteProject(id) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction("projects", "readwrite");
    tx.objectStore("projects").delete(id);
    tx.oncomplete = () => resolve(true);
    tx.onerror = () => reject(tx.error);
  });
}

// --- Live Wikipedia Fetcher (CORS enabled + 5s AbortController timeout) ---
async function fetchWikiSentences(slug) {
  const ac = new AbortController();
  const timer = setTimeout(() => ac.abort(), 5000);
  try {
    const url = `https://en.wikipedia.org/w/api.php?origin=*&action=query&prop=extracts|coordinates&explaintext=1&exsectionformat=plain&titles=${encodeURIComponent(slug)}&format=json`;
    const r = await fetch(url, { signal: ac.signal });
    if (!r.ok) return { title: slug.replace(/_/g, " "), sents: [], coords: null, pageUrl: `https://en.wikipedia.org/wiki/${encodeURIComponent(slug)}` };
    const data = await r.json();
    const page = Object.values(data?.query?.pages || {})[0] || {};
    const extract = String(page.extract || "").replace(/\[\d+\]/g, "").replace(/\([^)]*\)/g, "").replace(/==+[^=]+==+/g, " ");
    const sents = extract.split(/(?<=[.!?])\s+/).map((s) => s.trim()).filter((s) => s.length >= 40 && s.length <= 165);
    const c = page.coordinates?.[0];
    return {
      title: page.title || slug.replace(/_/g, " "),
      sents,
      coords: c ? [Number(c.lat), Number(c.lon)] : null,
      pageUrl: `https://en.wikipedia.org/wiki/${encodeURIComponent(slug)}`,
    };
  } catch {
    return { title: slug.replace(/_/g, " "), sents: [], coords: null, pageUrl: `https://en.wikipedia.org/wiki/${encodeURIComponent(slug)}` };
  } finally {
    clearTimeout(timer);
  }
}

async function selectStory(durationTarget) {
  const used = new Set(getUsedTopics());
  const fresh = CURATED_TOPICS.filter((t) => !used.has(t.topic_title.toLowerCase().trim()));
  const wantScenes = Math.max(3, Math.min(28, Math.round(durationTarget / 8)));

  if (fresh.length > 0) {
    const pick = fresh[Math.floor(Math.random() * fresh.length)];
    let beats = [...pick.beats];
    let sourceUrl = `https://en.wikipedia.org/wiki/${pick.wiki_slug}`;

    if (durationTarget > 45 || beats.length < wantScenes) {
      const wiki = await fetchWikiSentences(pick.wiki_slug);
      sourceUrl = wiki.pageUrl;
      const needed = wantScenes - beats.length;
      for (let i = 0; i < needed && i < wiki.sents.length; i++) {
        const sent = wiki.sents[i];
        const c1 = pick.characters[0];
        const c2 = pick.characters[1] || c1;
        beats.splice(beats.length - 1, 0, {
          stype: i % 3 === 0 ? "battle_clash" : "hybrid_map_balls",
          text: sent,
          sfx: i % 2 === 0 ? "whoosh" : "ping",
          zoom: 2.8 + (i % 3) * 0.7,
          zt: 3.6 + (i % 3) * 0.7,
          lat: pick.lat + ((i % 3) - 1) * 0.9,
          lon: pick.lon + (((i + 1) % 3) - 1) * 1.1,
          focus: pick.characters.map((c) => c.name),
          markers: [{ label: pick.topic_title.slice(0, 22), lat: pick.lat, lon: pick.lon, kind: pick.is_historical ? "battle" : "landmark" }],
          actors: [
            { name: c1.name, iso2: c1.iso2, expr: i % 2 === 0 ? "heroic" : "curious", pos: "left", tag: i % 2 === 0 ? `${c1.name}!` : "", acc: c1.accessory },
            { name: c2.name, iso2: c2.iso2, expr: i % 2 === 0 ? "shocked" : "smug", pos: "right", tag: "", acc: c2.accessory },
          ],
          kw: sent.split(/\s+/).filter((w) => w.length >= 6).slice(0, 2).map((w) => w.replace(/[.,!?]/g, "")),
        });
      }
    }
    recordUsedTopic(pick.topic_title);
    return { ...pick, beats: beats.slice(0, Math.max(pick.beats.length, wantScenes)), sourceUrl };
  }

  const seedPool = WIKI_SEEDS.filter((s) => !used.has(s[0].replace(/_/g, " ").toLowerCase()));
  const seed = (seedPool.length ? seedPool : WIKI_SEEDS)[Math.floor(Math.random() * (seedPool.length || WIKI_SEEDS.length))];
  const [slug, iso1, c1, iso2, c2, era, isHist, lat0, lon0] = seed;
  const wiki = await fetchWikiSentences(slug);
  const lat = wiki.coords ? wiki.coords[0] : lat0;
  const lon = wiki.coords ? wiki.coords[1] : lon0;
  const eraLabel = isHist ? (era < 0 ? `c. ${Math.abs(era)} BCE` : `c. ${era}`) : "Modern Geography";
  const chars = [{ name: c1, iso2: iso1, accessory: "none" }, { name: c2, iso2: iso2, accessory: "none" }];
  const sents = wiki.sents.length ? wiki.sents : [`${wiki.title} shaped the geography and history of ${c1} and ${c2}.`];
  const exprPairs = [
    ["angry", "shocked", "MY LAND!", "WAIT WHAT?!", "angry"],
    ["smug", "laughing", "Easy win!", "HAHA! Sure!", "funny"],
    ["heroic", "curious", "Watch this!", "How did that happen?", "excited"],
    ["shocked", "smug", "NO WAY!", "100% True!", "dramatic"],
  ];
  const envs = [
    isHist ? "battlefield" : "city",
    Math.abs(lat) > 58 ? "arctic" : "mountains",
    "ocean",
    "map_tactical",
  ];
  const cams = ["pan_right", "zoom_in", "pan_left", "zoom_out"];
  const beats = sents.slice(0, Math.max(2, wantScenes - 1)).map((sent, i) => {
    const [e1, e2, t1, t2, tone] = exprPairs[i % exprPairs.length];
    return {
      stype: i % 3 === 1 ? "battle_clash" : i % 3 === 2 ? "animated_map" : "hybrid_map_balls",
      env: envs[i % envs.length],
      cam: cams[i % cams.length],
      tone,
      text: sent,
      sfx: isHist && i % 2 === 1 ? "cannon" : i % 2 === 0 ? "ping" : "whoosh",
      zoom: 2.8 + (i % 3) * 0.65,
      zt: 3.6 + (i % 3) * 0.65,
      lat, lon,
      focus: [c1, c2],
      markers: [{ label: wiki.title.slice(0, 22), lat, lon, kind: isHist ? "battle" : "landmark" }],
      actors: [
        { name: c1, iso2: iso1, expr: e1, pos: "left", tag: i === 0 ? `${c1}!` : t1, acc: "none" },
        { name: c2, iso2: iso2, expr: e2, pos: "right", tag: t2, acc: "none" },
      ],
      kw: sent.split(/\s+/).filter((w) => w.length >= 6).slice(0, 2).map((w) => w.replace(/[.,!?]/g, "")),
    };
  });
  beats.push({
    stype: "hybrid_map_balls",
    env: "city",
    cam: "zoom_out",
    tone: "excited",
    text: "That's 100% real history — smash like and subscribe for the next Countryballs map!",
    sfx: "sparkle",
    zoom: 2.6, zt: 3.3, lat, lon, focus: [c1, c2],
    markers: [{ label: wiki.title.slice(0, 22), lat, lon, kind: "landmark" }],
    actors: [
      { name: c1, iso2: iso1, expr: "laughing", pos: "left", tag: "Like & Subscribe!", acc: "none" },
      { name: c2, iso2: iso2, expr: "happy", pos: "right", tag: "See you next!", acc: "none" },
    ],
    kw: ["true", "like", "subscribe"],
  });
  recordUsedTopic(wiki.title);
  return {
    topic_title: wiki.title,
    topic_category: "World History Explained Through Maps",
    era_year: era,
    is_historical: isHist,
    era_label: eraLabel,
    music_mood: isHist ? "dramatic" : "educational",
    characters: chars,
    fact_check_summary: `Grounded in Wikipedia summary for ${wiki.title}.`,
    beats,
    sourceUrl: wiki.pageUrl,
  };
}

// --- GeoJSON & Tile Helpers with strict timeouts ---
const geoCache = new Map();
async function loadGeoFeatures(eraYear, isHistorical) {
  let path = "/assets/geo/ne_50m_admin_0_countries.geojson";
  let label = "Modern International Borders";
  if (isHistorical && eraYear != null) {
    let snap = HISTORICAL_SNAPSHOT_YEARS[0];
    for (const y of HISTORICAL_SNAPSHOT_YEARS) {
      if (Math.abs(y - eraYear) < Math.abs(snap - eraYear)) snap = y;
    }
    const tag = snap < 0 ? `bc${Math.abs(snap)}` : String(snap);
    path = `/assets/geo/historical/world_${tag}.geojson`;
    label = snap < 0 ? `Historical Borders • ${Math.abs(snap)} BCE` : `Historical Borders • c. ${snap}`;
  }
  if (!geoCache.has(path)) {
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), 7000);
    try {
      const r = await fetch(path, { signal: ac.signal });
      if (!r.ok) throw new Error("geo missing");
      const json = await r.json();
      const feats = (json.features || []).map((f) => ({
        name: String(f.properties?.NAME || f.properties?.ADMIN || "").toLowerCase(),
        iso2: String(f.properties?.ISO_A2 || "").toLowerCase(),
        geom: f.geometry,
      }));
      geoCache.set(path, { feats, label });
    } catch {
      geoCache.set(path, { feats: [], label });
    } finally {
      clearTimeout(timer);
    }
  }
  return geoCache.get(path);
}

function lonLatToWorld(lon, lat) {
  const x = (lon + 180) / 360;
  const lc = Math.max(-84, Math.min(84, lat));
  const lr = (lc * Math.PI) / 180;
  const y = (1 - Math.log(Math.tan(lr) + 1 / Math.cos(lr)) / Math.PI) / 2;
  return [x, y];
}

const tileImgCache = new Map();
function loadImageCors(url, timeoutMs = 4500) {
  if (tileImgCache.has(url)) return tileImgCache.get(url);
  const p = new Promise((resolve) => {
    let done = false;
    const finish = (val) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      resolve(val);
    };
    const timer = setTimeout(() => finish(null), timeoutMs);
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => finish(img);
    img.onerror = () => finish(null);
    img.src = url;
  });
  tileImgCache.set(url, p);
  return p;
}

async function buildMapPlate(beat, isHistorical, eraYear, width, height) {
  const pw = Math.round(width * 1.32);
  const ph = Math.round(height * 1.32);
  const plate = document.createElement("canvas");
  plate.width = pw;
  plate.height = ph;
  const ctx = plate.getContext("2d");

  const effZoom = Math.max(1.2, Math.min(7.5, beat.zoom || 3.0));
  const worldPx = Math.min(pw, ph) * (0.95 * Math.pow(1.58, effZoom - 1.0));
  const z = Math.max(2, Math.min(6, Math.round(Math.log2(Math.max(256, worldPx) / 256))));
  const tileWorld = 256 * (1 << z);
  const scale = worldPx / tileWorld;

  const [cxn, cyn] = lonLatToWorld(beat.lon, beat.lat);
  const cxTile = cxn * tileWorld;
  const cyTile = cyn * tileWorld;
  const halfW = (pw * 0.5) / scale;
  const halfH = (ph * 0.5) / scale;
  const tx0 = Math.floor((cxTile - halfW) / 256);
  const tx1 = Math.floor((cxTile + halfW) / 256);
  const ty0 = Math.max(0, Math.floor((cyTile - halfH) / 256));
  const ty1 = Math.min((1 << z) - 1, Math.floor((cyTile + halfH) / 256));

  const grad = ctx.createLinearGradient(0, 0, 0, ph);
  grad.addColorStop(0, "#7ec3f5");
  grad.addColorStop(1, "#4a90d9");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, pw, ph);

  const service = isHistorical
    ? "World_Physical_Map"
    : beat.stype === "battle_clash"
      ? "World_Imagery"
      : "World_Topo_Map";

  const n = 1 << z;
  const jobs = [];
  for (let ty = ty0; ty <= ty1; ty++) {
    for (let tx = tx0; tx <= tx1; tx++) {
      const wx = ((tx % n) + n) % n;
      const url = `https://server.arcgisonline.com/ArcGIS/rest/services/${service}/MapServer/tile/${z}/${ty}/${wx}`;
      jobs.push(loadImageCors(url, 4500).then((img) => ({ img, tx, ty })));
    }
  }
  const tiles = await Promise.all(jobs);
  ctx.save();
  try { ctx.filter = "saturate(1.26) contrast(1.07)"; } catch {}
  for (const { img, tx, ty } of tiles) {
    if (!img) continue;
    const dx = (tx * 256 - (cxTile - halfW)) * scale;
    const dy = (ty * 256 - (cyTile - halfH)) * scale;
    ctx.drawImage(img, dx, dy, 256 * scale + 1, 256 * scale + 1);
  }
  ctx.restore();

  const geo = await loadGeoFeatures(eraYear, isHistorical);
  const focusLower = (beat.focus || []).map((f) => f.toLowerCase());
  const colors = [
    ["rgba(255,115,24,0.40)", "#ff5500"],
    ["rgba(37,99,235,0.38)", "#1d4ed8"],
    ["rgba(225,29,72,0.38)", "#e11d48"],
    ["rgba(16,185,129,0.38)", "#059669"],
    ["rgba(147,51,234,0.38)", "#7e22ce"],
    ["rgba(245,158,11,0.38)", "#d97706"],
  ];

  function traceGeom(geom) {
    if (!geom) return;
    const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
    for (const poly of polys) {
      const ring = poly[0];
      if (!ring || ring.length < 3) continue;
      ctx.beginPath();
      let prevX = null;
      for (let i = 0; i < ring.length; i++) {
        const [wx, wy] = lonLatToWorld(ring[i][0], ring[i][1]);
        let dx = wx - cxn;
        if (dx > 0.5) dx -= 1;
        else if (dx < -0.5) dx += 1;
        const px = pw * 0.5 + dx * worldPx;
        const py = ph * 0.5 + (wy - cyn) * worldPx;
        if (i === 0 || (prevX !== null && Math.abs(px - prevX) > pw * 0.6)) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
        prevX = px;
      }
      ctx.closePath();
      ctx.stroke();
    }
  }

  // Soft geopolitical atlas tinting + crisp country borders for visible neighbors
  geo.feats.forEach((f, fi) => {
    const polys = f.geom?.type === "Polygon" ? [f.geom.coordinates] : f.geom?.type === "MultiPolygon" ? f.geom.coordinates : [];
    const tint = ATLAS_TINTS[fi % ATLAS_TINTS.length];
    for (const poly of polys) {
      const ring = poly[0];
      if (!ring || ring.length < 3) continue;
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      const pts = [];
      for (let i = 0; i < ring.length; i++) {
        const [wx, wy] = lonLatToWorld(ring[i][0], ring[i][1]);
        let dx = wx - cxn;
        if (dx > 0.5) dx -= 1;
        else if (dx < -0.5) dx += 1;
        const px = pw * 0.5 + dx * worldPx;
        const py = ph * 0.5 + (wy - cyn) * worldPx;
        if (px < minX) minX = px;
        if (px > maxX) maxX = px;
        if (py < minY) minY = py;
        if (py > maxY) maxY = py;
        pts.push([px, py]);
      }
      if (maxX < 0 || minX > pw || maxY < 0 || minY > ph) continue;
      ctx.beginPath();
      for (let i = 0; i < pts.length; i++) {
        const [px, py] = pts[i];
        if (i === 0 || Math.abs(px - pts[i - 1][0]) > pw * 0.6) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fillStyle = tint;
      ctx.fill();
      ctx.strokeStyle = isHistorical ? "rgba(65,52,38,0.72)" : "rgba(15,23,42,0.48)";
      ctx.lineWidth = Math.max(1.4, pw / 680);
      ctx.stroke();
    }
  });

  for (const f of geo.feats) {
    const idx = focusLower.findIndex((t) => t === f.name || t === f.iso2 || (t.length > 3 && f.name.includes(t)));
    if (idx === -1) continue;
    const [fillC, edgeC] = colors[idx % colors.length];
    const polys = f.geom?.type === "Polygon" ? [f.geom.coordinates] : f.geom?.type === "MultiPolygon" ? f.geom.coordinates : [];
    for (const poly of polys) {
      const ring = poly[0];
      if (!ring || ring.length < 3) continue;
      ctx.beginPath();
      for (let i = 0; i < ring.length; i++) {
        const [wx, wy] = lonLatToWorld(ring[i][0], ring[i][1]);
        let dx = wx - cxn;
        if (dx > 0.5) dx -= 1;
        else if (dx < -0.5) dx += 1;
        const px = pw * 0.5 + dx * worldPx;
        const py = ph * 0.5 + (wy - cyn) * worldPx;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fillStyle = fillC;
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = Math.max(4, pw / 280);
      ctx.stroke();
      ctx.strokeStyle = edgeC;
      ctx.lineWidth = Math.max(2, pw / 450);
      ctx.stroke();
    }
  }

  return { canvas: plate, pw, ph, worldPx, cxn, cyn, eraLabel: geo.label };
}

// --- 3D Countryball Sprite Builder (true object-fit:cover circle crop!) ---
const ballCache = new Map();
async function getBallSprite(iso2, ballPx) {
  const key = `v2_${iso2}_${ballPx}`;
  if (ballCache.has(key)) return ballCache.get(key);
  let flagImg = null;
  if (HISTORICAL_FLAG_SVGS[iso2]) {
    const uri = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(HISTORICAL_FLAG_SVGS[iso2]);
    flagImg = await loadImageCors(uri, 4000);
  } else {
    flagImg = await loadImageCors(`/assets/flags/${(iso2 || "un").toLowerCase()}.svg`, 4000);
  }
  const c = document.createElement("canvas");
  c.width = ballPx;
  c.height = ballPx;
  const ctx = c.getContext("2d");
  const outline = Math.max(5, Math.round(ballPx * 0.026));
  const r = (ballPx - outline * 2) * 0.5;
  const cx = ballPx * 0.5;
  const cy = ballPx * 0.5;

  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.clip();
  if (flagImg) {
    // Cover-crop keeps circular emblems (Japan, India, South Korea, Brazil) perfectly round!
    const iw = flagImg.naturalWidth || 640;
    const ih = flagImg.naturalHeight || 480;
    const d = r * 2;
    const scale = Math.max(d / iw, d / ih);
    const dw = iw * scale;
    const dh = ih * scale;
    ctx.drawImage(flagImg, cx - dw / 2, cy - dh / 2, dw, dh);
  } else {
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(0, 0, ballPx, ballPx);
  }

  const shine = ctx.createRadialGradient(cx - r * 0.34, cy - r * 0.36, r * 0.05, cx, cy, r * 1.1);
  shine.addColorStop(0, "rgba(255,255,255,0.42)");
  shine.addColorStop(0.32, "rgba(255,255,255,0.06)");
  shine.addColorStop(0.68, "rgba(0,0,0,0)");
  shine.addColorStop(1, "rgba(8,12,24,0.56)");
  ctx.fillStyle = shine;
  ctx.fillRect(0, 0, ballPx, ballPx);
  ctx.restore();

  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.strokeStyle = "#0b101b";
  ctx.lineWidth = outline;
  ctx.stroke();

  ballCache.set(key, c);
  return c;
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function drawActor(ctx, ball, x, y, r, expr, acc, tag, lookDir, isBlink, mouthOpen, t) {
  ctx.save();
  const isAngry = expr === "angry" || expr === "furious";
  const isLaugh = expr === "laughing";
  const shakeX = isAngry ? Math.sin(t * 46) * r * 0.042 : 0;
  ctx.translate(x + shakeX, y);

  ctx.fillStyle = "rgba(10,14,24,0.38)";
  ctx.beginPath();
  ctx.ellipse(0, r * 0.96, r * 0.82, r * 0.18, 0, 0, Math.PI * 2);
  ctx.fill();

  const bob = Math.abs(Math.sin(t * (isLaugh ? 11.5 : 5.2))) * r * (isLaugh ? 0.18 : 0.12);
  const sy = 1 + mouthOpen * 0.045 + (isLaugh ? Math.sin(t * 23) * 0.03 : 0);
  const sx = 1 / Math.sqrt(sy);
  ctx.translate(0, -bob);
  ctx.scale(sx, sy);

  const d = r * 2.12;
  ctx.drawImage(ball, -d / 2, -d / 2, d, d);

  const eyeY = -r * 0.14;
  const eyeSep = r * 0.30;
  const exR = r * 0.17;
  const eyR = isBlink ? r * 0.03 : r * (expr === "shocked" ? 0.25 : 0.20);
  for (const side of [-1, 1]) {
    const ex = side * eyeSep + lookDir * r * 0.06;
    if ((expr === "happy" || isLaugh) && !isBlink) {
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = Math.max(3.5, r * 0.075);
      ctx.beginPath();
      ctx.arc(ex, eyeY + eyR * 0.25, exR, Math.PI * 1.1, Math.PI * 1.9);
      ctx.stroke();
    } else if ((expr === "smug" || expr === "suspicious") && !isBlink) {
      ctx.fillStyle = "#fcfdff";
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = Math.max(3, r * 0.045);
      ctx.beginPath();
      ctx.ellipse(ex, eyeY, exR, eyR, 0, 0, Math.PI);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      ctx.arc(ex + lookDir * r * 0.05, eyeY + eyR * 0.38, r * 0.07, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.fillStyle = "#fcfdff";
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = Math.max(3, r * 0.045);
      ctx.beginPath();
      ctx.ellipse(ex, eyeY, exR, eyR, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      if (!isBlink) {
        ctx.fillStyle = "#0f172a";
        ctx.beginPath();
        ctx.arc(ex + lookDir * r * 0.05, eyeY, r * (expr === "shocked" ? 0.045 : 0.075), 0, Math.PI * 2);
        ctx.fill();
      }
      if (isAngry) {
        ctx.strokeStyle = "#0f172a";
        ctx.lineWidth = Math.max(4, r * 0.07);
        ctx.beginPath();
        ctx.moveTo(ex - side * exR * 1.05, eyeY - eyR * 0.35);
        ctx.lineTo(ex + side * exR * 1.05, eyeY - eyR * 1.25);
        ctx.stroke();
      }
    }
  }

  // Comic anger cross mark or shocked sweat drop
  if (isAngry) {
    ctx.strokeStyle = "#ef4444";
    ctx.lineWidth = Math.max(3, r * 0.055);
    const vx = r * 0.48;
    const vy = -r * 0.52;
    ctx.beginPath();
    ctx.arc(vx - r * 0.09, vy - r * 0.09, r * 0.08, 0, Math.PI * 0.6);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(vx + r * 0.09, vy + r * 0.09, r * 0.08, Math.PI, Math.PI * 1.6);
    ctx.stroke();
  } else if (expr === "shocked" || expr === "worried") {
    ctx.fillStyle = "#38bdf8";
    ctx.beginPath();
    ctx.moveTo(r * 0.56, -r * 0.56);
    ctx.quadraticCurveTo(r * 0.68, -r * 0.34, r * 0.56, -r * 0.26);
    ctx.quadraticCurveTo(r * 0.44, -r * 0.34, r * 0.56, -r * 0.56);
    ctx.fill();
  }

  // Animated speaking / laughing / emotion mouth
  const my = r * 0.28;
  const mw = r * 0.27;
  ctx.strokeStyle = "#0f172a";
  ctx.lineWidth = Math.max(3, r * 0.042);
  if (isLaugh) {
    const mh = r * (0.18 + 0.08 * Math.abs(Math.sin(t * 15)));
    ctx.fillStyle = "#7d182a";
    ctx.beginPath();
    ctx.arc(0, my - r * 0.05, mw * 0.95, 0, Math.PI);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#fb7185";
    ctx.beginPath();
    ctx.ellipse(0, my + mh * 0.35, mw * 0.45, mh * 0.32, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (mouthOpen > 0.2) {
    const mh = r * (0.09 + 0.14 * mouthOpen);
    ctx.fillStyle = "#7d182a";
    ctx.beginPath();
    ctx.ellipse(0, my, mw * 0.85, mh, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (expr === "happy" || expr === "heroic" || expr === "smug") {
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.arc(0, my - r * 0.05, mw * 0.8, 0, Math.PI);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else if (expr === "shocked") {
    ctx.fillStyle = "#7d182a";
    ctx.beginPath();
    ctx.arc(0, my, r * 0.11, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(0, my + r * 0.14, mw * 0.7, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();
  }

  if (acc === "tophat") {
    ctx.fillStyle = "#161820";
    ctx.fillRect(-r * 0.58, -r * 0.94, r * 1.16, r * 0.14);
    ctx.fillRect(-r * 0.36, -r * 1.48, r * 0.72, r * 0.56);
    ctx.fillStyle = "#c82337";
    ctx.fillRect(-r * 0.36, -r * 1.08, r * 0.72, r * 0.12);
  } else if (acc === "beret") {
    ctx.fillStyle = "#1e3a8a";
    ctx.beginPath();
    ctx.ellipse(-r * 0.1, -r * 0.88, r * 0.58, r * 0.24, -0.1, 0, Math.PI * 2);
    ctx.fill();
  } else if (acc === "crown") {
    ctx.fillStyle = "#facc15";
    ctx.beginPath();
    ctx.moveTo(-r * 0.42, -r * 0.86);
    ctx.lineTo(-r * 0.48, -r * 1.32);
    ctx.lineTo(-r * 0.18, -r * 1.08);
    ctx.lineTo(0, -r * 1.42);
    ctx.lineTo(r * 0.18, -r * 1.08);
    ctx.lineTo(r * 0.48, -r * 1.32);
    ctx.lineTo(r * 0.42, -r * 0.86);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else if (acc === "sunglasses") {
    ctx.fillStyle = "#0b101b";
    ctx.fillRect(-r * 0.46, eyeY - r * 0.1, r * 0.38, r * 0.2);
    ctx.fillRect(r * 0.08, eyeY - r * 0.1, r * 0.38, r * 0.2);
    ctx.fillRect(-r * 0.08, eyeY - r * 0.04, r * 0.16, r * 0.05);
  } else if (acc === "helmet") {
    ctx.fillStyle = "#526052";
    ctx.beginPath();
    ctx.arc(0, -r * 0.12, r * 0.98, Math.PI * 1.08, Math.PI * 1.92);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  if (tag) {
    const fsz = Math.max(16, Math.round(r * 0.24));
    ctx.font = `800 ${fsz}px "Segoe UI", Arial, sans-serif`;
    const tw = ctx.measureText(tag).width;
    const bw = tw + fsz * 1.1;
    const bh = fsz * 1.85;
    const by = acc === "tophat" || acc === "crown" ? -r * 1.65 - bh : -r * 1.15 - bh;
    ctx.fillStyle = "rgba(255,255,255,0.96)";
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 3;
    roundRect(ctx, -bw / 2, by, bw, bh, bh / 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#0f172a";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(tag, 0, by + bh / 2);
  }

  ctx.restore();
}

// --- Real Male Spoken Voice-Over + Clean Music & Foley SFX (Zero Buzz, Zero Drone!) ---
async function fetchBeatVoiceover(text, voice, tone, decodeCtx) {
  for (let attempt = 0; attempt < 2; attempt++) {
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), 10000);
    try {
      const url = `/api/tts?text=${encodeURIComponent(text)}&lang=en&voice=${encodeURIComponent(voice)}&tone=${encodeURIComponent(tone || "excited")}`;
      const r = await fetch(url, { signal: ac.signal });
      if (!r.ok) continue;
      const ab = await r.arrayBuffer();
      if (!ab || ab.byteLength < 256) continue;
      return await decodeCtx.decodeAudioData(ab.slice(0));
    } catch {
      // retry once
    } finally {
      clearTimeout(timer);
    }
    await sleep(250);
  }
  return null;
}

async function prepareBeatTimings(beats, durationTarget, maleVoice) {
  const OfflineCtx = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  const decodeCtx = new OfflineCtx(1, 48000, 48000);
  // Process up to 3 TTS requests at a time so long videos never hit rate-limits
  const speechBufs = new Array(beats.length).fill(null);
  let idx = 0;
  async function worker() {
    while (idx < beats.length) {
      const myIdx = idx++;
      const b = beats[myIdx];
      speechBufs[myIdx] = await fetchBeatVoiceover(b.text, maleVoice, b.tone || "excited", decodeCtx);
    }
  }
  await Promise.all([worker(), worker(), worker()]);
  const hasSpeech = speechBufs.some(Boolean);

  if (!hasSpeech) {
    const beatDur = durationTarget / beats.length;
    const timings = beats.map((_, i) => ({
      start: i * beatDur,
      dur: beatDur,
      speechBuf: null,
      rate: 1.0,
      spokenDur: beatDur * 0.85,
    }));
    return { timings, actualDuration: durationTarget, hasSpeech: false };
  }

  const gap = 0.25;
  const rawDurs = beats.map((_, i) => {
    const buf = speechBufs[i];
    return buf ? Math.max(1.8, buf.duration + gap) : 3.2;
  });
  const totalRaw = rawDurs.reduce((a, b) => a + b, 0);
  // Fit gently within target duration (up to 1.12x speed) or expand slightly so NO speech is cut off
  const rate = totalRaw > durationTarget ? Math.min(1.12, totalRaw / durationTarget) : 1.0;

  let cursor = 0;
  const timings = beats.map((_, i) => {
    const buf = speechBufs[i];
    const scaled = rawDurs[i] / rate;
    const extraPad = totalRaw < durationTarget ? (durationTarget - totalRaw) / beats.length : 0;
    const dur = scaled + extraPad;
    const spokenDur = buf ? buf.duration / rate : dur * 0.8;
    const item = { start: cursor, dur, speechBuf: buf, rate, spokenDur };
    cursor += dur;
    return item;
  });

  return { timings, actualDuration: Math.max(durationTarget, cursor), hasSpeech: true };
}

async function synthesizeOfflineStereoAudio(mood, beats, timings, durationSec, sampleRate = 48000) {
  const numFrames = Math.max(sampleRate, Math.ceil(durationSec * sampleRate));
  const OfflineCtx = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  const ctx = new OfflineCtx(2, numFrames, sampleRate);

  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -10;
  comp.knee.value = 12;
  comp.ratio.value = 4;
  comp.attack.value = 0.005;
  comp.release.value = 0.15;
  comp.connect(ctx.destination);

  const master = ctx.createGain();
  master.gain.value = 0.92;
  master.connect(comp);

  // 1. Spoken Voice-Over Track (crystal-clear dominant foreground!)
  const voiceBus = ctx.createGain();
  voiceBus.gain.value = 1.25;
  voiceBus.connect(master);

  // 2. Clean, subtle high-passed musical arpeggio (ducked low under speech!)
  const musicFilter = ctx.createBiquadFilter();
  musicFilter.type = "highpass";
  musicFilter.frequency.value = 200;
  const musicDuck = ctx.createGain();
  musicDuck.gain.value = 0.14;
  musicFilter.connect(musicDuck).connect(master);

  for (const tm of timings) {
    if (tm.speechBuf) {
      const src = ctx.createBufferSource();
      src.buffer = tm.speechBuf;
      src.playbackRate.value = tm.rate;
      src.connect(voiceBus);
      src.start(tm.start);

      // Duck music very quietly under speech so narration is 100% clear
      const duckEnd = Math.min(durationSec, tm.start + tm.spokenDur);
      musicDuck.gain.setValueAtTime(0.06, tm.start);
      musicDuck.gain.setValueAtTime(0.06, Math.max(tm.start, duckEnd - 0.05));
      musicDuck.gain.linearRampToValueAtTime(0.14, Math.min(durationSec, duckEnd + 0.15));
    }
  }

  const chordSets = {
    dramatic: [[293.66, 349.23, 440.0, 523.25], [261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 440.0]],
    comedy: [[261.63, 329.63, 392.0, 523.25], [293.66, 349.23, 440.0, 587.33], [196.0, 246.94, 293.66, 392.0]],
    educational: [[220.0, 261.63, 329.63, 440.0], [196.0, 246.94, 293.66, 392.0], [261.63, 329.63, 392.0, 523.25]],
    cinematic: [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 440.0], [293.66, 349.23, 440.0, 523.25]],
  };
  const chords = chordSets[mood] || chordSets.cinematic;
  const noteStep = 0.45;
  for (let n = 0; n * noteStep < durationSec - 0.15; n++) {
    const t0 = n * noteStep;
    const ch = chords[Math.floor(n / 4) % chords.length];
    const freq = ch[n % ch.length];
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.linearRampToValueAtTime(0.14, t0 + 0.025);
    g.gain.exponentialRampToValueAtTime(0.0008, Math.min(durationSec, t0 + 0.40));
    osc.connect(g).connect(musicFilter);
    osc.start(t0);
    osc.stop(Math.min(durationSec, t0 + 0.42));
  }

  // 3. Clean musical Foley SFX cues (no harsh sawtooth buzz)
  const sfxBus = ctx.createGain();
  sfxBus.gain.value = 0.28;
  sfxBus.connect(master);

  beats.forEach((beat, bi) => {
    const t = timings[bi]?.start ?? 0;
    if (t < 0 || t >= durationSec - 0.1) return;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    const cue = beat.sfx || "whoosh";
    if (cue === "cannon") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(160, t);
      osc.frequency.exponentialRampToValueAtTime(62, t + 0.22);
      g.gain.setValueAtTime(0.45, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
    } else if (cue === "sparkle") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(880, t);
      osc.frequency.setValueAtTime(1320, t + 0.08);
      g.gain.setValueAtTime(0.24, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.28);
    } else if (cue === "ping") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(1046, t);
      g.gain.setValueAtTime(0.22, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.22);
    } else {
      osc.type = "sine";
      osc.frequency.setValueAtTime(340, t);
      osc.frequency.exponentialRampToValueAtTime(660, t + 0.11);
      g.gain.setValueAtTime(0.20, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.14);
    }
    osc.connect(g).connect(sfxBus);
    osc.start(t);
    osc.stop(Math.min(durationSec, t + 0.30));
  });

  return await ctx.startRendering();
}

function buildSrtFromBeats(beats, timings) {
  const fmt = (sec) => {
    const ms = Math.max(0, Math.round(sec * 1000));
    const h = String(Math.floor(ms / 3600000)).padStart(2, "0");
    const m = String(Math.floor((ms % 3600000) / 60000)).padStart(2, "0");
    const s = String(Math.floor((ms % 60000) / 1000)).padStart(2, "0");
    const r = String(ms % 1000).padStart(3, "0");
    return `${h}:${m}:${s},${r}`;
  };
  let out = "";
  let idx = 1;
  beats.forEach((b, bi) => {
    const tm = timings[bi];
    const words = b.text.split(/\s+/);
    const chunks = [];
    for (let i = 0; i < words.length; i += 4) chunks.push(words.slice(i, i + 4).join(" "));
    const speakSpan = Math.min(tm.dur, Math.max(1.2, tm.spokenDur));
    const step = speakSpan / Math.max(1, chunks.length);
    chunks.forEach((txt, ci) => {
      const s0 = tm.start + ci * step;
      out += `${idx++}\n${fmt(s0)} --> ${fmt(s0 + step)}\n${txt}\n\n`;
    });
  });
  return out;
}

function inferBeatEnv(beat, isHistorical) {
  if (beat.env) return beat.env;
  if (beat.stype === "battle_clash") return "battlefield";
  if (Math.abs(beat.lat || 0) > 60) return "arctic";
  if (isHistorical) return "desert";
  return beat.stype === "animated_map" ? "ocean" : "city";
}

function drawSceneEnvironment(ctx, w, h, env, tSec) {
  ctx.save();
  if (env === "battlefield") {
    // Warm tactical haze + rising battle embers
    const g = ctx.createLinearGradient(0, h * 0.50, 0, h);
    g.addColorStop(0, "rgba(127,29,29,0)");
    g.addColorStop(1, "rgba(24,10,10,0.52)");
    ctx.fillStyle = g;
    ctx.fillRect(0, h * 0.50, w, h * 0.50);
    for (let i = 0; i < 14; i++) {
      const ex = ((i * 97 + tSec * (28 + (i % 5) * 9)) % w);
      const ey = h - (((tSec * (65 + (i % 4) * 18) + i * 83) % (h * 0.45)));
      ctx.fillStyle = i % 2 === 0 ? "rgba(251,146,60,0.75)" : "rgba(250,204,21,0.65)";
      ctx.beginPath();
      ctx.arc(ex, ey, 2.2 + (i % 3), 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (env === "city") {
    // Stylized city skyline horizon behind the Countryballs
    ctx.fillStyle = "rgba(15,23,42,0.34)";
    const base = h * 0.82;
    const cols = 14;
    const bw = w / cols;
    for (let i = 0; i < cols; i++) {
      const bh = ((i * 47 + 29) % 7 + 2) * (h * 0.018);
      ctx.fillRect(i * bw, base - bh, bw + 1, h - (base - bh));
    }
  } else if (env === "arctic" || env === "mountains") {
    // Crisp alpine mountain silhouettes + drifting snow
    ctx.fillStyle = "rgba(241,245,249,0.28)";
    ctx.beginPath();
    ctx.moveTo(0, h * 0.82);
    for (let i = 0; i <= 8; i++) {
      const px = (i / 8) * w;
      const py = i % 2 === 0 ? h * 0.80 : h * 0.68 - ((i * 19) % 30);
      ctx.lineTo(px, py);
    }
    ctx.lineTo(w, h);
    ctx.lineTo(0, h);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,0.65)";
    for (let i = 0; i < 16; i++) {
      const sx = (i * 73 + Math.sin(tSec + i) * 20 + w) % w;
      const sy = (tSec * 55 + i * 91) % h;
      ctx.beginPath();
      ctx.arc(sx, sy, 2.0 + (i % 2), 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (env === "ocean") {
    // Shimmering water wave glints
    ctx.strokeStyle = "rgba(186,230,253,0.32)";
    ctx.lineWidth = 2.5;
    for (let i = 0; i < 6; i++) {
      const wy = h * (0.62 + i * 0.055);
      const wx = ((tSec * 45 + i * 130) % (w + 120)) - 60;
      ctx.beginPath();
      ctx.moveTo(wx, wy);
      ctx.quadraticCurveTo(wx + 25, wy - 6, wx + 50, wy);
      ctx.stroke();
    }
  } else if (env === "desert") {
    // Warm golden parchment atmosphere
    const g = ctx.createLinearGradient(0, h * 0.55, 0, h);
    g.addColorStop(0, "rgba(217,119,6,0)");
    g.addColorStop(1, "rgba(120,53,15,0.40)");
    ctx.fillStyle = g;
    ctx.fillRect(0, h * 0.55, w, h * 0.45);
  }
  ctx.restore();
}

function drawFrameToCanvas(ctx, w, h, story, plates, ballMap, ballR, tSec, timings, totalDuration) {
  let bi = story.beats.length - 1;
  for (let i = 0; i < timings.length; i++) {
    if (tSec < timings[i].start + timings[i].dur) {
      bi = i;
      break;
    }
  }
  const tm = timings[bi];
  const localT = Math.max(0, tSec - tm.start);
  const bProg = Math.min(1, localT / Math.max(0.1, tm.dur));
  const speechProg = Math.min(1, localT / Math.max(0.1, tm.spokenDur));
  const isSpeaking = localT <= tm.spokenDur;
  const beat = story.beats[bi];
  const plate = plates[bi];

  const ease = 0.5 - 0.5 * Math.cos(Math.PI * bProg);
  const zr = Math.max(0.92, Math.min(1.32, (beat.zt || beat.zoom) / Math.max(1, beat.zoom || 3)));
  const curScale = 1 + (zr - 1) * ease;
  const cw = plate.pw / curScale;
  const ch = plate.ph / curScale;

  // Dynamic camera pan choreography (never static center-only!)
  const camMode = beat.cam || (bi % 3 === 0 ? "pan_right" : bi % 3 === 1 ? "pan_left" : "zoom_in");
  const maxPanX = Math.max(0, (plate.pw - cw) * 0.42);
  const maxPanY = Math.max(0, (plate.ph - ch) * 0.35);
  let panX = 0;
  let panY = 0;
  if (camMode === "pan_right") panX = (ease - 0.5) * 2 * maxPanX;
  else if (camMode === "pan_left") panX = (0.5 - ease) * 2 * maxPanX;
  else if (camMode === "zoom_out") panY = (0.5 - ease) * maxPanY;
  else panY = (ease - 0.5) * maxPanY;

  const isFight = beat.stype === "battle_clash" && (beat.actors || []).length >= 2;
  const clashImpulse = isFight ? Math.abs(Math.sin(bProg * Math.PI * 2)) : 0;
  const shakeX = clashImpulse > 0.55 ? Math.sin(tSec * 58) * (w * 0.008) : 0;
  const shakeY = clashImpulse > 0.55 ? Math.cos(tSec * 49) * (h * 0.005) : 0;

  const sx0 = Math.max(0, Math.min(plate.pw - cw, (plate.pw - cw) / 2 + panX));
  const sy0 = Math.max(0, Math.min(plate.ph - ch, (plate.ph - ch) / 2 + panY));
  ctx.drawImage(plate.canvas, sx0, sy0, cw, ch, shakeX, shakeY, w, h);

  const toXY = (lat, lon) => {
    const [wx, wy] = lonLatToWorld(lon, lat);
    let dx = wx - plate.cxn;
    if (dx > 0.5) dx -= 1;
    else if (dx < -0.5) dx += 1;
    const px = plate.pw * 0.5 + dx * plate.worldPx;
    const py = plate.ph * 0.5 + (wy - plate.cyn) * plate.worldPx;
    return [((px - sx0) / cw) * w + shakeX, ((py - sy0) / ch) * h + shakeY];
  };

  if (beat.route) {
    const [sx, sy] = toXY(beat.route.fl, beat.route.fo);
    const [ex, ey] = toXY(beat.route.tl, beat.route.to);
    const mx = (sx + ex) / 2;
    const my = (sy + ey) / 2 - Math.max(30, Math.abs(ex - sx) * 0.2);
    const maxT = Math.min(1, bProg * 1.3);
    ctx.beginPath();
    let tipX = sx, tipY = sy, prevTipX = sx, prevTipY = sy;
    for (let i = 0; i <= 28; i++) {
      const tt = (i / 28) * maxT;
      const bx = (1 - tt) ** 2 * sx + 2 * (1 - tt) * tt * mx + tt ** 2 * ex;
      const by = (1 - tt) ** 2 * sy + 2 * (1 - tt) * tt * my + tt ** 2 * ey;
      if (i === 0) ctx.moveTo(bx, by);
      else ctx.lineTo(bx, by);
      prevTipX = tipX; prevTipY = tipY;
      tipX = bx; tipY = by;
    }
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = Math.max(6, w / 120);
    ctx.stroke();
    ctx.strokeStyle = beat.route.style === "battle" ? "#ea4335" : "#1a73e8";
    ctx.lineWidth = Math.max(3, w / 200);
    ctx.stroke();

    // Animated arrowhead at the tip of the route
    if (maxT > 0.08) {
      const ang = Math.atan2(tipY - prevTipY, tipX - prevTipX);
      const head = Math.max(12, w / 48);
      ctx.fillStyle = beat.route.style === "battle" ? "#ea4335" : "#1a73e8";
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(tipX - head * Math.cos(ang - 0.5), tipY - head * Math.sin(ang - 0.5));
      ctx.lineTo(tipX - head * Math.cos(ang + 0.5), tipY - head * Math.sin(ang + 0.5));
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  }

  for (const m of beat.markers || []) {
    const [mx, my] = toXY(m.lat, m.lon);
    const col = m.kind === "battle" ? "#ef4444" : "#2563eb";
    const pr = Math.max(12, w / 52);
    // Pulsing radar ring around marker
    const pulse = (tSec * 1.4) % 1;
    ctx.strokeStyle = m.kind === "battle" ? `rgba(239,68,68,${(1 - pulse) * 0.75})` : `rgba(37,99,235,${(1 - pulse) * 0.75})`;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(mx, my - pr, pr * (1.2 + pulse * 2.2), 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = col;
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(mx, my - pr, pr, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.arc(mx, my - pr, pr * 0.36, 0, Math.PI * 2);
    ctx.fill();
    ctx.font = `700 ${Math.max(16, Math.round(w / 44))}px "Segoe UI", Arial, sans-serif`;
    const lw = ctx.measureText(m.label).width + 22;
    const lh = Math.max(28, w / 26);
    ctx.fillStyle = "rgba(255,255,255,0.94)";
    roundRect(ctx, mx - lw / 2, my - pr * 2.2 - lh, lw, lh, 8);
    ctx.fill();
    ctx.fillStyle = "#202124";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(m.label, mx, my - pr * 2.2 - lh / 2);
  }

  const isBlink = tSec % 3.2 > 2.95;

  // Draw geo-anchored neighboring Countryballs directly on their map territories (upper map zone only — never disturbing the 2 main talking balls!)
  const placedMapBalls = [];
  const miniR = Math.max(16, Math.round(ballR * 0.25));
  const mainIsos = new Set((beat.actors || []).map((a) => a.iso2));
  for (const [mIso, mLat, mLon, mAcc, mExpr] of MAP_COUNTRYBALL_ANCHORS) {
    if (mainIsos.has(mIso) && (beat.actors || []).length >= 2) continue;
    const mBall = ballMap[mIso];
    if (!mBall) continue;
    const [mx, my] = toXY(mLat, mLon);
    // Strictly keep inside upper/mid map area so it NEVER crowds or overlaps the 2 main foreground balls
    if (mx < w * 0.08 || mx > w * 0.92 || my < h * 0.14 || my > h * 0.49) continue;
    const tooClose = placedMapBalls.some(([px, py]) => Math.hypot(px - mx, py - my) < miniR * 2.8);
    if (tooClose) continue;
    placedMapBalls.push([mx, my]);
    const look = mx < w * 0.5 ? 0.5 : -0.5;
    drawActor(ctx, mBall, mx, my, miniR, mExpr, mAcc, "", look, isBlink, 0, tSec + placedMapBalls.length * 0.7);
  }

  // Scene-specific environment & horizon atmosphere
  drawSceneEnvironment(ctx, w, h, inferBeatEnv(beat, story.is_historical), tSec);

  const gBot = ctx.createLinearGradient(0, h * 0.56, 0, h);
  gBot.addColorStop(0, "rgba(10,14,26,0)");
  gBot.addColorStop(1, "rgba(10,14,26,0.48)");
  ctx.fillStyle = gBot;
  ctx.fillRect(0, h * 0.56, w, h * 0.44);

  const stageY = h * 0.70;
  const mouthOpen = isSpeaking ? (0.25 + 0.55 * Math.abs(Math.sin(tSec * 14))) : 0.0;
  const entryHop = localT < 0.28 ? Math.sin((localT / 0.28) * Math.PI) * (ballR * 0.22) : 0;

  (beat.actors || []).forEach((a, ai) => {
    const ball = ballMap[a.iso2];
    if (!ball) return;
    let ax = a.pos === "left" ? w * 0.28 : a.pos === "right" ? w * 0.72 : w * 0.5;
    if (isFight) {
      const lunge = Math.max(0, Math.sin(bProg * Math.PI * 2)) * (w * 0.09);
      ax += a.pos === "left" ? lunge : -lunge;
    }
    const actorMouth = (ai === 0 || Math.floor(tSec * 1.2) % 2 === ai % 2) ? mouthOpen : mouthOpen * 0.25;
    drawActor(ctx, ball, ax, stageY - entryHop, ballR * (beat.stype === "animated_map" ? 0.78 : 1), a.expr, a.acc, bProg > 0.14 ? a.tag : "", a.pos === "left" ? 0.6 : -0.6, isBlink, actorMouth, tSec + ai);
  });

  // Smooth 0.18s scene-entry flash dissolve
  if (localT < 0.18 && bi > 0) {
    ctx.fillStyle = `rgba(255,255,255,${(1 - localT / 0.18) * 0.22})`;
    ctx.fillRect(0, 0, w, h);
  }

  const hudTxt = `${story.era_label}  •  ${story.topic_title}`.slice(0, 48);
  ctx.font = `800 ${Math.max(18, Math.round(w / 36))}px "Segoe UI", Arial, sans-serif`;
  const hw = Math.min(w * 0.92, ctx.measureText(hudTxt).width + 44);
  ctx.fillStyle = "rgba(10,15,28,0.85)";
  ctx.strokeStyle = "rgba(56,189,248,0.8)";
  ctx.lineWidth = 2;
  roundRect(ctx, (w - hw) / 2, h * 0.025, hw, Math.max(44, h * 0.036), 14);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#f1f5f9";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(hudTxt, w / 2, h * 0.025 + Math.max(44, h * 0.036) / 2);

  const bTxt = plate.eraLabel;
  ctx.font = `700 ${Math.max(14, Math.round(w / 50))}px "Segoe UI", Arial, sans-serif`;
  const bw = ctx.measureText(bTxt).width + 26;
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.strokeStyle = "#1a73e8";
  ctx.lineWidth = 2;
  roundRect(ctx, w * 0.05, h * 0.085, bw, Math.max(32, h * 0.026), 10);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#202124";
  ctx.textAlign = "left";
  ctx.fillText(bTxt, w * 0.05 + 13, h * 0.085 + Math.max(32, h * 0.026) / 2);

  if (totalDuration - tSec <= 2.8) {
    const lTxt = "LIKE & SUBSCRIBE FOR MORE!";
    ctx.font = `900 ${Math.max(18, Math.round(w / 32))}px "Segoe UI", Arial, sans-serif`;
    const lw = ctx.measureText(lTxt).width + 48;
    ctx.fillStyle = "#dc2626";
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 3;
    roundRect(ctx, (w - lw) / 2, h * 0.145, lw, Math.max(46, h * 0.04), 24);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#ffffff";
    ctx.textAlign = "center";
    ctx.fillText(lTxt, w / 2, h * 0.145 + Math.max(46, h * 0.04) / 2);
  }

  const words = beat.text.split(/\s+/);
  const wi = Math.min(words.length - 1, Math.floor(speechProg * words.length));
  const winStart = Math.max(0, Math.floor(wi / 4) * 4);
  const phrase = words.slice(winStart, winStart + 4);
  const cfsz = Math.max(34, Math.round(w * 0.056));
  ctx.font = `900 ${cfsz}px "Segoe UI", Arial, sans-serif`;
  const spaceW = ctx.measureText(" ").width;
  const totalW = phrase.reduce((acc, wd) => acc + ctx.measureText(wd).width, 0) + spaceW * Math.max(0, phrase.length - 1);
  let tx = (w - totalW) / 2;
  const ty = h * 0.89;
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  ctx.lineWidth = Math.max(5, cfsz * 0.14);
  ctx.strokeStyle = "#090d16";
  const kwSet = new Set((beat.kw || []).map((k) => k.toLowerCase()));
  phrase.forEach((wd, idx) => {
    const isActive = winStart + idx === wi;
    const clean = wd.toLowerCase().replace(/[^a-z0-9]/g, "");
    ctx.fillStyle = isActive ? "#ffc838" : kwSet.has(clean) ? "#5ef0ff" : "#ffffff";
    ctx.strokeText(wd, tx, ty);
    ctx.fillText(wd, tx, ty);
    tx += ctx.measureText(wd).width + spaceW;
  });
}

async function pickH264Config(w, h, fps) {
  if (typeof VideoEncoder === "undefined") return null;
  const bitrate = w >= 2160 ? 12_000_000 : w >= 1440 ? 8_000_000 : w >= 1080 ? 5_500_000 : 3_200_000;
  const candidates = ["avc1.42001f", "avc1.42E01E", "avc1.4d0028", "avc1.640028", "avc1.640033", "avc1.640034", "avc1.64003c"];
  for (const codec of candidates) {
    try {
      const cfg = { codec, width: w, height: h, bitrate, framerate: fps, hardwareAcceleration: "prefer-hardware" };
      const res = await VideoEncoder.isConfigSupported(cfg);
      if (res.supported) return cfg;
      const swCfg = { codec, width: w, height: h, bitrate, framerate: fps, hardwareAcceleration: "no-preference" };
      const swRes = await VideoEncoder.isConfigSupported(swCfg);
      if (swRes.supported) return swCfg;
    } catch {}
  }
  return null;
}

async function encodeWithWebCodecs({ w, h, fps, totalDuration, story, plates, ballMap, ballR, timings, canvasEl, ctx, onProgress }) {
  const videoConfig = await pickH264Config(w, h, fps);
  if (!videoConfig) return null;

  const encodedAudio = await encodeAudioWithWebCodecs("mp4a.40.2", story, timings, totalDuration, onProgress);

  const hasAudio = encodedAudio.length > 0;
  const target = new ArrayBufferTarget();
  const muxer = new Muxer({
    target,
    video: { codec: "avc", width: w, height: h },
    audio: hasAudio ? { codec: "aac", numberOfChannels: 2, sampleRate: 48000 } : undefined,
    fastStart: "in-memory",
    firstTimestampBehavior: "offset",
  });

  if (hasAudio) {
    for (const item of encodedAudio) {
      muxer.addAudioChunk(item.chunk, item.meta);
    }
  }

  let encodeError = null;
  const videoEncoder = new VideoEncoder({
    output: (chunk, meta) => muxer.addVideoChunk(chunk, meta),
    error: (e) => { encodeError = e; },
  });
  videoEncoder.configure(videoConfig);

  // Deterministic frame-by-frame render (NEVER drops to 1 FPS!)
  const totalFrames = Math.max(1, Math.round(totalDuration * fps));
  const frameDurUs = Math.round(1_000_000 / fps);
  let thumbDataUrl = null;

  for (let i = 0; i < totalFrames; i++) {
    if (encodeError) throw encodeError;
    const tSec = i / fps;
    drawFrameToCanvas(ctx, w, h, story, plates, ballMap, ballR, tSec, timings, totalDuration);

    if (!thumbDataUrl && i === Math.floor(totalFrames * 0.12)) {
      thumbDataUrl = canvasEl.toDataURL("image/png");
    }

    const vf = new VideoFrame(canvasEl, {
      timestamp: i * frameDurUs,
      duration: frameDurUs,
    });
    videoEncoder.encode(vf, { keyFrame: i % (fps * 2) === 0 });
    vf.close();

    while (videoEncoder.encodeQueueSize > 8) await sleep(4);
    if (i % 4 === 0) {
      const pct = Math.min(97, 24 + Math.round(((i + 1) / totalFrames) * 73));
      onProgress(pct, `Rendering frame ${i + 1}/${totalFrames} (${w}x${h} @ ${fps} FPS — exact playable MP4)`);
      await sleep(0);
    }
  }

  onProgress(98, "Finalizing seekable H.264/AAC MP4 container...");
  await videoEncoder.flush();
  videoEncoder.close();
  muxer.finalize();

  return {
    blob: new Blob([target.buffer], { type: "video/mp4" }),
    ext: "mp4",
    encoder: hasAudio ? "webcodecs_h264_aac" : "webcodecs_h264",
    hasAudio,
    thumbDataUrl: thumbDataUrl || canvasEl.toDataURL("image/png"),
  };
}

async function pickWebmVideoConfig(w, h, fps) {
  if (typeof VideoEncoder === "undefined") return null;
  const bitrate = w >= 2160 ? 12_000_000 : w >= 1440 ? 8_000_000 : w >= 1080 ? 5_500_000 : 3_200_000;
  const candidates = [
    { codec: "vp09.00.31.08", muxCodec: "V_VP9" },
    { codec: "vp09.00.41.08", muxCodec: "V_VP9" },
    { codec: "vp8", muxCodec: "V_VP8" },
  ];
  for (const { codec, muxCodec } of candidates) {
    try {
      const cfg = { codec, width: w, height: h, bitrate, framerate: fps, hardwareAcceleration: "no-preference" };
      const res = await VideoEncoder.isConfigSupported(cfg);
      if (res.supported) return { cfg, muxCodec };
    } catch {}
  }
  return null;
}

async function encodeAudioWithWebCodecs(codec, story, timings, totalDuration, onProgress) {
  const encodedAudio = [];
  if (typeof AudioEncoder === "undefined" || typeof AudioData === "undefined") return encodedAudio;
  try {
    const audioConfig = { codec, numberOfChannels: 2, sampleRate: 48000, bitrate: 128_000 };
    const res = await AudioEncoder.isConfigSupported(audioConfig);
    if (!res.supported) return encodedAudio;
    onProgress(20, "Mixing spoken voice-over, clean music & Foley SFX...");
    const audioBuf = await synthesizeOfflineStereoAudio(story.music_mood, story.beats, timings, totalDuration, 48000);
    let audioErr = null;
    const audioEncoder = new AudioEncoder({
      output: (chunk, meta) => encodedAudio.push({ chunk, meta }),
      error: (e) => { audioErr = e; },
    });
    audioEncoder.configure(audioConfig);

    const ch0 = audioBuf.getChannelData(0);
    const ch1 = audioBuf.getChannelData(1);
    const totalSamples = ch0.length;
    const block = 1024;
    for (let offset = 0; offset < totalSamples; offset += block) {
      if (audioErr) break;
      const count = Math.min(block, totalSamples - offset);
      const planar = new Float32Array(count * 2);
      planar.set(ch0.subarray(offset, offset + count), 0);
      planar.set(ch1.subarray(offset, offset + count), count);
      const ad = new AudioData({
        format: "f32-planar",
        sampleRate: 48000,
        numberOfFrames: count,
        numberOfChannels: 2,
        timestamp: Math.round((offset / 48000) * 1_000_000),
        data: planar,
      });
      audioEncoder.encode(ad);
      ad.close();
      while (audioEncoder.encodeQueueSize > 32) await sleep(2);
    }
    await audioEncoder.flush();
    audioEncoder.close();
    if (audioErr) encodedAudio.length = 0;
  } catch (e) {
    console.warn(`AudioEncoder (${codec}) unavailable, continuing video-only:`, e);
    encodedAudio.length = 0;
  }
  return encodedAudio;
}

async function encodeWithWebCodecsWebm({ w, h, fps, totalDuration, story, plates, ballMap, ballR, timings, canvasEl, ctx, onProgress }) {
  const picked = await pickWebmVideoConfig(w, h, fps);
  if (!picked) return null;

  const encodedAudio = await encodeAudioWithWebCodecs("opus", story, timings, totalDuration, onProgress);
  const hasAudio = encodedAudio.length > 0;

  const target = new WebmArrayBufferTarget();
  const muxer = new WebmMuxer({
    target,
    video: { codec: picked.muxCodec, width: w, height: h, frameRate: fps },
    audio: hasAudio ? { codec: "A_OPUS", numberOfChannels: 2, sampleRate: 48000 } : undefined,
    firstTimestampBehavior: "offset",
  });

  if (hasAudio) {
    for (const item of encodedAudio) {
      muxer.addAudioChunk(item.chunk, item.meta);
    }
  }

  let encodeError = null;
  const videoEncoder = new VideoEncoder({
    output: (chunk, meta) => muxer.addVideoChunk(chunk, meta),
    error: (e) => { encodeError = e; },
  });
  videoEncoder.configure(picked.cfg);

  const totalFrames = Math.max(1, Math.round(totalDuration * fps));
  const frameDurUs = Math.round(1_000_000 / fps);
  let thumbDataUrl = null;

  for (let i = 0; i < totalFrames; i++) {
    if (encodeError) throw encodeError;
    drawFrameToCanvas(ctx, w, h, story, plates, ballMap, ballR, i / fps, timings, totalDuration);
    if (!thumbDataUrl && i === Math.floor(totalFrames * 0.12)) {
      thumbDataUrl = canvasEl.toDataURL("image/png");
    }
    const vf = new VideoFrame(canvasEl, { timestamp: i * frameDurUs, duration: frameDurUs });
    videoEncoder.encode(vf, { keyFrame: i % (fps * 2) === 0 });
    vf.close();
    while (videoEncoder.encodeQueueSize > 8) await sleep(4);
    if (i % 4 === 0) {
      const pct = Math.min(97, 24 + Math.round(((i + 1) / totalFrames) * 73));
      onProgress(pct, `Rendering frame ${i + 1}/${totalFrames} (${w}x${h} @ ${fps} FPS — seekable WebM)`);
      await sleep(0);
    }
  }

  onProgress(98, "Finalizing seekable VP9/Opus WebM container...");
  await videoEncoder.flush();
  videoEncoder.close();
  muxer.finalize();

  return {
    blob: new Blob([target.buffer], { type: "video/webm" }),
    ext: "webm",
    encoder: hasAudio ? `webcodecs_${picked.muxCodec.toLowerCase()}_opus` : `webcodecs_${picked.muxCodec.toLowerCase()}`,
    hasAudio,
    thumbDataUrl: thumbDataUrl || canvasEl.toDataURL("image/png"),
  };
}

async function encodeWithMediaRecorderFallback({ w, h, fps, totalDuration, story, plates, ballMap, ballR, timings, canvasEl, ctx, onProgress }) {
  const mimeCandidates = ["video/webm;codecs=vp8,opus", "video/webm;codecs=vp9,opus", "video/webm", "video/mp4"];
  const chosenMime = mimeCandidates.find((m) => window.MediaRecorder?.isTypeSupported?.(m)) || "";
  const ext = chosenMime.includes("mp4") ? "mp4" : "webm";

  const stream = canvasEl.captureStream(0);
  const track = stream.getVideoTracks()[0];
  const recorder = new MediaRecorder(stream, chosenMime ? { mimeType: chosenMime, videoBitsPerSecond: 3_500_000 } : undefined);
  const chunks = [];
  recorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
  const stopDone = new Promise((res) => {
    const t = setTimeout(res, 4000);
    recorder.onstop = () => { clearTimeout(t); res(); };
  });
  recorder.start(200);

  const totalFrames = Math.max(1, Math.round(totalDuration * fps));
  const startWall = performance.now();
  const stepMs = 1000 / fps;
  let thumbDataUrl = null;
  for (let i = 0; i < totalFrames; i++) {
    drawFrameToCanvas(ctx, w, h, story, plates, ballMap, ballR, i / fps, timings, totalDuration);
    if (track?.requestFrame) track.requestFrame();
    if (!thumbDataUrl && i === Math.floor(totalFrames * 0.12)) thumbDataUrl = canvasEl.toDataURL("image/png");
    if (i % 5 === 0) {
      onProgress(Math.min(97, 24 + Math.round(((i + 1) / totalFrames) * 73)), `Recording frame ${i + 1}/${totalFrames} (${w}x${h} @ ${fps} FPS)`);
    }
    const waitMs = Math.max(0, startWall + (i + 1) * stepMs - performance.now());
    if (waitMs > 1) await sleep(waitMs);
  }
  recorder.stop();
  await stopDone;
  return {
    blob: new Blob(chunks, { type: chosenMime || "video/webm" }),
    ext,
    encoder: "mediarecorder_fallback",
    hasAudio: false,
    thumbDataUrl: thumbDataUrl || canvasEl.toDataURL("image/png"),
  };
}

export async function runBrowserProduction({ resolution, fps, durationTarget, canvasEl, onProgress }) {
  const [rawW, rawH] = RESOLUTION_MAP[resolution] || [1080, 1920];
  const isMobile = /Android|iPhone|iPad/i.test(navigator.userAgent);
  // Keep mobile recording crisp & crash-free
  const w = isMobile && rawW > 1080 ? 720 : rawW;
  const h = isMobile && rawH > 1920 ? 1280 : rawH;
  const recFps = Math.min(60, Math.max(24, Number(fps) || 30));

  canvasEl.width = w;
  canvasEl.height = h;
  const ctx = canvasEl.getContext("2d");

  onProgress(5, "Selecting unique Countryballs story & verifying facts...");
  const story = await selectStory(durationTarget);
  const maleVoice = MALE_VOICES[Math.floor(Math.random() * MALE_VOICES.length)];

  onProgress(10, `Recording expressive male voice-over (${maleVoice}) & Esri maps for "${story.topic_title}"...`);
  const [{ timings, actualDuration, hasSpeech }, plates] = await Promise.all([
    prepareBeatTimings(story.beats, durationTarget, maleVoice),
    Promise.all(story.beats.map((b) => buildMapPlate(b, story.is_historical, story.era_year, w, h))),
  ]);
  const ballR = Math.round(w * 0.165);
  const ballPx = Math.round(ballR * 2.2);
  const ballMap = {};
  const neededIsos = new Set(story.characters.map((c) => c.iso2));
  for (const b of story.beats) {
    for (const a of b.actors || []) neededIsos.add(a.iso2);
  }
  for (const [mIso] of MAP_COUNTRYBALL_ANCHORS) neededIsos.add(mIso);
  await Promise.all([...neededIsos].map(async (iso) => {
    ballMap[iso] = await getBallSprite(iso, ballPx);
  }));

  let result = await encodeWithWebCodecs({
    w, h, fps: recFps, totalDuration: actualDuration, story, plates, ballMap, ballR, timings, canvasEl, ctx, onProgress,
  });
  if (!result) {
    result = await encodeWithWebCodecsWebm({
      w, h, fps: recFps, totalDuration: actualDuration, story, plates, ballMap, ballR, timings, canvasEl, ctx, onProgress,
    });
  }
  if (!result) {
    onProgress(22, "Using compatibility recorder fallback...");
    result = await encodeWithMediaRecorderFallback({
      w, h, fps: recFps, totalDuration: actualDuration, story, plates, ballMap, ballR, timings, canvasEl, ctx, onProgress,
    });
  }

  const srtText = buildSrtFromBeats(story.beats, timings);
  const srtBlob = new Blob([srtText], { type: "text/plain;charset=utf-8" });
  const id = Math.random().toString(16).slice(2, 14);
  const filename = `country_world_${id}_${w}x${h}_${recFps}fps.${result.ext}`;

  const project = {
    id,
    status: "completed",
    stage: "completed",
    progress: 100,
    stage_message: "Production complete! Real seekable video ready to play & download.",
    resolution,
    width: w,
    height: h,
    fps: recFps,
    duration_target: durationTarget,
    topic_title: story.topic_title,
    topic_category: story.topic_category,
    era_label: story.era_label,
    filename,
    ext: result.ext,
    video_blob: result.blob,
    srt_blob: srtBlob,
    thumbnail_data_url: result.thumbDataUrl,
    metadata: {
      title: `${story.topic_title} #Shorts`.slice(0, 98),
      description: `${story.fact_check_summary}\n\nSource: ${story.sourceUrl}\n\n#Shorts #Countryballs #WorldHistory #Geography`,
    },
    story: { sources: [{ title: `${story.topic_title} - Wikipedia`, url: story.sourceUrl }] },
    qa_report: {
      width: w,
      height: h,
      fps: recFps,
      duration_sec: Number(actualDuration.toFixed(1)),
      file_size_mb: Number((result.blob.size / (1024 * 1024)).toFixed(2)),
      encoder: result.encoder || "webcodecs",
      has_audio: Boolean(result.hasAudio),
      has_voiceover: hasSpeech,
    },
    browser_mode: true,
    created_at: new Date().toISOString(),
  };

  await idbSaveProject(project);
  return project;
}
