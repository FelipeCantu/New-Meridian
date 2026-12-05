"use client";

import { useEffect, useRef } from "react";
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/examples/jsm/loaders/DRACOLoader.js";
import { NAV_SECTIONS } from "./Nav";

const KF = [
  // ── HERO  — face-on, slightly low, taking in the full statue ─────────────
  { t: 0.00, p: [  0,   0.6,  8.5], l: [0, -0.5,  0] },
  { t: 0.06, p: [  3,   0.9,  8.2], l: [0,  0.0,  0] },  // drift right, start orbit

  // ── ORBIT RIGHT — reveal the profile ─────────────────────────────────────
  { t: 0.13, p: [  7.5, 1.4,  4.5], l: [0,  0.2,  0] },  // right profile
  { t: 0.20, p: [  8.0, 2.6, -0.5], l: [0,  0.8,  0] },  // behind-right, rising toward crown

  // ── BEHIND HEAD — epic crown silhouette against the abyss ────────────────
  { t: 0.28, p: [  2,   5.2, -5.5], l: [0,  2.2,  0] },  // directly behind, above crown
  { t: 0.35, p: [ -3,   5.0, -5.0], l: [0,  2.0,  0] },  // sweep behind-left, still high

  // ── ORBIT LEFT — opposite profile ────────────────────────────────────────
  { t: 0.43, p: [ -8.0, 2.2,  0.5], l: [0,  0.4,  0] },  // left-side profile
  { t: 0.50, p: [ -5.5, 1.0,  6.0], l: [0, -0.3,  0] },  // front-left, coming around

  // ── RETURN FRONT + TORSO REVEAL ──────────────────────────────────────────
  { t: 0.57, p: [  0,   0.2,  7.0], l: [0, -1.5,  0] },  // close-up front, face & chest
  { t: 0.63, p: [  0,  -1.2,  7.5], l: [0, -3.5,  0] },  // low angle: seabed, torso, buried effect

  // ── BRIDGE TO ENDING ─────────────────────────────────────────────────────
  { t: 0.70, p: [  0,   0.8, -2.8], l: [0,  0.4, -8] },  // pass behind into ending
  { t: 0.78, p: [ -5,   0.4, -5.5], l: [0,  0.8,  0] },  // ── END KEPT ────
  { t: 0.86, p: [  0,  -1.2,  9.0], l: [0,  0.4,  0] },
  { t: 0.93, p: [  0,  -2.2, 10.0], l: [0, -0.6,  0] },
  { t: 1.00, p: [  0,  -3.2, 11.5], l: [0, -1.2,  0] },
];

const SECTIONS: [string, number, number, number][] = [
  ["s-hero",      0.00, 0.10, 0],
  ["s-about",     0.14, 0.34, 1],
  ["s-threshold", 0.56, 0.72, 2],
  ["s-album",     0.75, 0.88, 3],
  ["s-tour",      0.88, 0.97, 4],
  ["s-contact",   0.95, 1.00, 5],
];

// Vertical field of view. Three.js keeps the vertical FOV fixed, so on tall,
// narrow (portrait) screens the sides get cut off and the statue is cropped.
// Below a square aspect, widen the vertical FOV so the horizontal view stays
// what a square screen would see, capped to avoid fisheye distortion.
const BASE_FOV = 55;
const MAX_FOV = 75;
function fovForAspect(aspect: number): number {
  if (aspect >= 1) return BASE_FOV;
  const halfH = Math.tan(THREE.MathUtils.degToRad(BASE_FOV / 2));
  const fov = THREE.MathUtils.radToDeg(2 * Math.atan(halfH / aspect));
  return Math.min(fov, MAX_FOV);
}

// Nav hash names (#about, #tour, …) → SECTIONS index
const NAV_KEYS: Record<string, number> = NAV_SECTIONS;

export default function Scene3D() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    let W = window.innerWidth;
    let H = window.innerHeight;

    // ── RENDERER ──────────────────────────────────────────
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(W, H);
    renderer.setClearColor(0x0c2f31);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.90;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.outputColorSpace = THREE.SRGBColorSpace;

    // ── SCENE ─────────────────────────────────────────────
    const scene = new THREE.Scene();
    // Deep ocean fog — dense enough to fully dissolve the floor edges before
    // they reach the camera. At density 0.055, 95% fog coverage kicks in at
    // ~54 units — well inside the FADE_END (80 units) on the floor mesh.
    scene.fog = new THREE.FogExp2(0x0c2f31, 0.055);
    // Fog-matched backdrop dome: the background goes through the same fog and
    // tone mapping as the seabed, so there is no visible horizon line.
    const backdrop = new THREE.Mesh(
      new THREE.SphereGeometry(200, 32, 16),
      new THREE.MeshBasicMaterial({ color: 0x0c2f31, side: THREE.BackSide, fog: true })
    );
    scene.add(backdrop);

    const camera = new THREE.PerspectiveCamera(fovForAspect(W / H), W / H, 0.05, 300);
    camera.position.set(0, 0.6, 8.5);
    const clock = new THREE.Clock();

    // ── POST-PROCESSING ───────────────────────────────────
    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.85, 0.75, 0.6);
    composer.addPass(bloom);

    // ── Seeded RNG ────────────────────────────────────────
    let _s = 42;
    const rng = () => ((_s = (_s * 9301 + 49297) % 233280) / 233280);


    // ════════════════════════════════
    //  LIGHTING
    // ════════════════════════════════
    // Deep ocean ambient — cool blue-teal wash
    scene.add(new THREE.AmbientLight(0x0c2f2a, 5.5));

    // Filtered sunlight from the surface above — blue-green shaft
    const surfaceLight = new THREE.DirectionalLight(0x40a0c0, 1.6);
    surfaceLight.position.set(2, 20, 5);
    surfaceLight.castShadow = true;
    surfaceLight.shadow.mapSize.set(1024, 1024);
    scene.add(surfaceLight);

    // Floor bounce — subtle teal from below (seafloor scatter)
    const floorBounce = new THREE.HemisphereLight(0x001820, 0x002810, 1.2);
    scene.add(floorBounce);

    // Lantern glow — warm amber-green like old glass filtering the flame
    const bulbPt = new THREE.PointLight(0x6fe68a, 18, 48);
    bulbPt.position.set(0, 3.8, 0);
    bulbPt.castShadow = true;
    bulbPt.shadow.mapSize.set(1024, 1024);
    bulbPt.shadow.bias = -0.002;
    scene.add(bulbPt);

    // Warm key — rakes across ceramic glaze from front-top
    const keyLight = new THREE.DirectionalLight(0xcfe3d6, 1.5);
    keyLight.position.set(-2, 8, 9);
    keyLight.castShadow = true;
    scene.add(keyLight);

    // Cool back rim — deep teal/blue separates head from darkness
    const rimBack = new THREE.DirectionalLight(0x0a4870, 1.6);
    rimBack.position.set(0, 3, -12);
    scene.add(rimBack);

    // Side fill — subtle blue from the right
    const sideFill = new THREE.DirectionalLight(0x061828, 1.0);
    sideFill.position.set(9, 2, 4);
    scene.add(sideFill);

    // Drifting caustic lights — 6 shimmering underwater light patches
    const causticA = new THREE.PointLight(0x006496, 9, 38);
    causticA.position.set(4, 2, 6);
    scene.add(causticA);
    const causticB = new THREE.PointLight(0x0080b0, 8, 34);
    causticB.position.set(-5, 3, 5);
    scene.add(causticB);
    const causticC = new THREE.PointLight(0x004870, 7, 30);
    causticC.position.set(0, 1, 2);
    scene.add(causticC);
    const causticD = new THREE.PointLight(0x20a0b8, 6, 28);
    causticD.position.set(6, -2, -3);
    scene.add(causticD);
    const causticE = new THREE.PointLight(0x005878, 7, 32);
    causticE.position.set(-4, -1, -4);
    scene.add(causticE);
    const causticF = new THREE.PointLight(0x008898, 5, 24);
    causticF.position.set(2, 4, -6);
    scene.add(causticF);


    // Torso fill light — illuminates the statue body/shoulders below the chin
    // Positioned directly in front of the torso at mid-depth to reveal the marble
    const torsoFill = new THREE.PointLight(0x90c8e0, 5.0, 22);
    torsoFill.position.set(0, -6.0, 4);
    scene.add(torsoFill);
    const torsoFill2 = new THREE.PointLight(0xa8d0c0, 3.0, 18);
    torsoFill2.position.set(-2, -7.0, 3);
    scene.add(torsoFill2);

    // Interior glow (scroll-triggered)
    const interiorPt = new THREE.PointLight(0x80ffee, 0, 18);
    interiorPt.position.set(0, 0.8, 0);
    scene.add(interiorPt);

    // ════════════════════════════════
    //  HEAD — white glazed ceramic
    // ════════════════════════════════
    const dracoLoader = new DRACOLoader();
    dracoLoader.setDecoderPath("https://www.gstatic.com/draco/versioned/decoders/1.5.6/");
    const gltfLoader = new GLTFLoader();
    gltfLoader.setDRACOLoader(dracoLoader);

    const ceramicMat = new THREE.MeshPhysicalMaterial({
      color: 0xc4cbbb,          // weathered green-grey porcelain
      roughness: 0.42,
      metalness: 0.0,
      clearcoat: 0.35,
      clearcoatRoughness: 0.3,
      ior: 1.52,
    });

    // Head of Gaul — white glazed ceramic, cracked open (themed in Blender).
    // The bust model includes head, neck, and a frame/base below.
    // Positioned so the lower frame is buried in the seabed (floor at y=-9).
    // Materials named "NM_*" (inner glow, branches, blossoms, butterflies,
    // broken bisque edge) are authored in Blender and kept as-is; everything
    // else (the statue and the drifting shards) gets the glazed ceramic.
    const headGlowMats: THREE.MeshStandardMaterial[] = [];
    let headShards: THREE.Object3D | null = null;
    gltfLoader.load("/head.glb", (gltf) => {
      const headModel = gltf.scene;
      headModel.position.set(0, -3.5, 0);
      headModel.rotation.y = Math.PI / 2;
      headModel.traverse((child) => {
        if ((child as THREE.Mesh).isMesh) {
          const mesh = child as THREE.Mesh;
          const orig = mesh.material as THREE.MeshStandardMaterial;
          const name = orig?.name ?? "";
          if (name.startsWith("NM_")) {
            if (name === "NM_InnerGlow") {
              orig.emissiveIntensity = 2.2;
              headGlowMats.push(orig);
            } else if (name === "NM_Butterfly") {
              // Butterflies from the Blender model are hidden; firefly lights replace them
              mesh.visible = false;
            }
            mesh.castShadow = name !== "NM_InnerGlow";
            mesh.receiveShadow = name !== "NM_InnerGlow";
          } else {
            mesh.material = ceramicMat;
            mesh.castShadow = true;
            mesh.receiveShadow = true;
          }
          if (mesh.name.startsWith("NM_Shards")) headShards = mesh;
        }
      });
      scene.add(headModel);
    });


    // Inner shell (interior cavity glow)
    const innerPts = [
      new THREE.Vector2(0.28, -1.8), new THREE.Vector2(0.65, -1.0),
      new THREE.Vector2(1.25,  0.3), new THREE.Vector2(1.38,  1.3),
      new THREE.Vector2(1.18,  2.3), new THREE.Vector2(0.80,  3.0),
      new THREE.Vector2(0.45,  3.3),
    ];
    const innerMat = new THREE.MeshStandardMaterial({
      color: 0x10d0d0, emissive: new THREE.Color(0x20ffee), emissiveIntensity: 0.5,
      transparent: true, opacity: 0.0, side: THREE.BackSide, depthWrite: false,
    });
    scene.add(new THREE.Mesh(new THREE.LatheGeometry(innerPts, 64), innerMat));

    // ════════════════════════════════
    //  SHIP LANTERN — green glow
    // ════════════════════════════════
    // Rusty chain links hanging from above
    const chainMat = new THREE.MeshStandardMaterial({ color: 0x221810, roughness: 0.88, metalness: 0.55 });
    const chainGroup = new THREE.Group();
    for (let ci = 0; ci < 14; ci++) {
      const link = new THREE.Mesh(
        new THREE.TorusGeometry(0.052, 0.016, 5, 8),
        chainMat
      );
      link.position.y = ci * -0.24;
      link.rotation.y = ci % 2 === 0 ? 0 : Math.PI / 2;
      chainGroup.add(link);
    }
    chainGroup.position.set(0, 6.5, 0);
    scene.add(chainGroup);

    // Lantern wrapper — driven by sway animation
    let lanternGroup: THREE.Group | null = null;

    gltfLoader.load('/lantern.glb', (gltf) => {
      const lanternScene = gltf.scene;
      lanternScene.traverse((child) => {
        if ((child as THREE.Mesh).isMesh) {
          (child as THREE.Mesh).castShadow = true;
          (child as THREE.Mesh).receiveShadow = true;
        }
      });

      // Green flame glow inside the lantern glass
      const glowMesh = new THREE.Mesh(
        new THREE.SphereGeometry(0.24, 16, 12),
        new THREE.MeshBasicMaterial({
          color: 0x7dff9a, transparent: true, opacity: 0.75,
          blending: THREE.AdditiveBlending, depthWrite: false,
        })
      );
      lanternScene.add(glowMesh);

      const wrapper = new THREE.Group();
      wrapper.add(lanternScene);
      wrapper.scale.setScalar(0.90);
      wrapper.position.set(0, 3.8, 0);
      scene.add(wrapper);
      lanternGroup = wrapper;
    });

    // Soft green haze around the lantern — the water seems to glow
    const hazeCanvas = document.createElement("canvas");
    hazeCanvas.width = hazeCanvas.height = 256;
    const hctx = hazeCanvas.getContext("2d");
    if (hctx) {
      const grd = hctx.createRadialGradient(128, 128, 0, 128, 128, 128);
      grd.addColorStop(0.0, "rgba(190,255,200,1)");
      grd.addColorStop(0.18, "rgba(90,230,140,0.55)");
      grd.addColorStop(0.5, "rgba(30,130,90,0.18)");
      grd.addColorStop(1.0, "rgba(0,40,30,0)");
      hctx.fillStyle = grd;
      hctx.fillRect(0, 0, 256, 256);
    }
    const haze = new THREE.Sprite(new THREE.SpriteMaterial({
      map: new THREE.CanvasTexture(hazeCanvas),
      transparent: true, opacity: 0.2, depthWrite: false,
      blending: THREE.AdditiveBlending, fog: false,
    }));
    haze.scale.set(14, 14, 1);
    haze.position.set(0, 3.6, -1.0);
    scene.add(haze);

    // ════════════════════════════════
    //  OCEAN FLOOR
    // ════════════════════════════════
    // Large enough that edges are always inside the fog — 500 units so no edge
    // can ever reach the camera frustum before the fog swallows it completely.
    // Segment count kept moderate (60x60) for reasonable vertex density at center.
    const FLOOR_HALF = 250;
    const FLOOR_SEGS = 60;
    const floorGeo = new THREE.PlaneGeometry(
      FLOOR_HALF * 2, FLOOR_HALF * 2, FLOOR_SEGS, FLOOR_SEGS
    );

    // Gently undulate only the central region — outer verts stay flat so vertex
    // colors fade cleanly to zero without displaced silhouettes at the horizon.
    const fv = floorGeo.attributes.position.array as Float32Array;
    const fvCount = fv.length / 3;
    for (let i = 0; i < fvCount; i++) {
      const px = fv[i * 3];      // x in plane-local space (before rotation)
      const pz = fv[i * 3 + 1]; // y in plane-local space = world z after rotation
      const dist = Math.sqrt(px * px + pz * pz);
      // Only undulate within the inner 30 units — decoration near the statue
      const undulateStrength = Math.max(0, 1 - dist / 30) * 0.4;
      fv[i * 3 + 2] += (rng() - 0.5) * undulateStrength;
    }
    floorGeo.computeVertexNormals();

    // Radial vertex color fade — seabed color at center, fog color at edges.
    // This guarantees a seamless blend regardless of fog density or camera angle.
    const fogColor  = new THREE.Color(0x0c2f31); // must match scene.fog color
    const seabedColor = new THREE.Color(0x18281a);
    const floorColors = new Float32Array(fvCount * 3);
    // Fade starts at 20 units from center, fully reaches fog color by 80 units.
    // Everything beyond 80 units is pure fog color — invisible against the fog.
    const FADE_START = 20;
    const FADE_END   = 80;
    for (let i = 0; i < fvCount; i++) {
      const px = fv[i * 3];
      const pz = fv[i * 3 + 1];
      const dist = Math.sqrt(px * px + pz * pz);
      const t = Math.max(0, Math.min(1, (dist - FADE_START) / (FADE_END - FADE_START)));
      // Smoothstep for a natural rolloff
      const smooth = t * t * (3 - 2 * t);
      const col = seabedColor.clone().lerp(fogColor, smooth);
      floorColors[i * 3]     = col.r;
      floorColors[i * 3 + 1] = col.g;
      floorColors[i * 3 + 2] = col.b;
    }
    floorGeo.setAttribute("color", new THREE.BufferAttribute(floorColors, 3));

    const floor = new THREE.Mesh(floorGeo, new THREE.MeshStandardMaterial({
      color: 0xffffff,      // white so vertex colors drive the final tint
      vertexColors: true,
      roughness: 0.96, metalness: 0.0,
      // Emissive is zeroed at edges by vertex color — center gets a faint algae glow
      emissive: new THREE.Color(0x040a04), emissiveIntensity: 0.5,
    }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -9;
    floor.receiveShadow = true;
    scene.add(floor);

    // Lotus / lily pad positions (shared so the boulders keep clear of them)
    const LOTUS_SPOTS = [
      { a: 0.35, r: 3.2, pad: 1.4, flower: 1.25 },
      { a: 1.15, r: 4.4, pad: 1.1, flower: 0 },
      { a: 1.85, r: 3.0, pad: 1.6, flower: 1.4 },
      { a: 2.6,  r: 5.2, pad: 1.2, flower: 1.0 },
      { a: -0.6, r: 4.8, pad: 1.3, flower: 1.15 },
      { a: 3.4,  r: 3.6, pad: 1.0, flower: 0 },
      { a: -1.6, r: 3.4, pad: 1.2, flower: 0.9 },
      { a: 0.9,  r: 6.4, pad: 1.5, flower: 0 },
    ];

    // ════════════════════════════════
    //  BOULDERS — realistic weathered rock modelled in Blender (rocks.glb)
    // ════════════════════════════════
    // Big boulders sit outside the fish orbits, a medium ring frames the statue,
    // small stones scatter near the base. All keep clear of the lily pads and
    // of the low front camera shots (the +Z side of the statue).
    const rockSpawns: { x: number; z: number; sc: number; ry: number; tilt: number; v: number }[] = [];
    const FRONT = Math.PI / 2;
    function placeRocks(count: number, rMin: number, rMax: number, sMin: number, sMax: number) {
      let tries = 0;
      while (count > 0 && tries++ < 400) {
        const a = rng() * Math.PI * 2, r = rMin + rng() * (rMax - rMin);
        const x = Math.cos(a) * r, z = Math.sin(a) * r;
        const sc = sMin + rng() * (sMax - sMin);
        let da = Math.abs(a - FRONT); da = Math.min(da, Math.PI * 2 - da);
        if (r > 5 && da < 0.6) continue;
        const nearLotus = LOTUS_SPOTS.some(l =>
          Math.hypot(x - Math.cos(l.a) * l.r, z - Math.sin(l.a) * l.r) < l.pad * 0.9 + sc * 1.3);
        if (nearLotus) continue;
        const nearRock = rockSpawns.some(o => Math.hypot(x - o.x, z - o.z) < (o.sc + sc) * 1.1);
        if (nearRock) continue;
        rockSpawns.push({ x, z, sc, ry: rng() * Math.PI * 2, tilt: (rng() - 0.5) * 0.2, v: Math.floor(rng() * 5) });
        count--;
      }
    }
    placeRocks(9, 11, 17, 2.2, 3.4);
    placeRocks(10, 7.5, 10.5, 1.1, 1.9);
    placeRocks(14, 2.6, 7.0, 0.35, 0.8);

    gltfLoader.load("/rocks.glb", (gltf) => {
      const variants = [0, 1, 2, 3, 4].map(i => gltf.scene.getObjectByName(`Rock_${i}`));
      rockSpawns.forEach(p => {
        const tmpl = variants[p.v];
        if (!tmpl) return;
        const rock = tmpl.clone(true);
        rock.position.set(0, 0, 0);
        rock.traverse(c => { if ((c as THREE.Mesh).isMesh) { c.castShadow = true; c.receiveShadow = true; } });
        const g = new THREE.Group();
        g.add(rock);
        g.scale.setScalar(p.sc);
        g.rotation.set(p.tilt, p.ry, p.tilt * 0.5);
        g.position.set(p.x, -9.15 - p.sc * 0.08, p.z);   // settle slightly into the sand
        scene.add(g);
      });
    });






    // ════════════════════════════════
    //  REALISTIC FISH
    // ════════════════════════════════

    // Species from the artwork, modelled in Blender (reef_fish.glb):
    // juvenile emperor angelfish, lionfish, comet goldfish, koi, lined surgeonfish.
    // Each fish is ~1 unit long, nose toward local +X, and swims with a
    // vertex-shader body wave that grows toward the tail.
    const FISH_SPECIES = [
      { node: "Fish_Angel",   count: 4, size: 1.0,  speed: 0.32, freq: 6.0,  amp: 0.035, yMin: -5, yMax: 3 },
      { node: "Fish_Lion",    count: 3, size: 1.2,  speed: 0.14, freq: 3.0,  amp: 0.025, yMin: -4.5, yMax: 0 },
      { node: "Fish_Gold",    count: 5, size: 0.75, speed: 0.36, freq: 7.5,  amp: 0.06,  yMin: -4, yMax: 4 },
      { node: "Fish_Koi",     count: 3, size: 1.35, speed: 0.30, freq: 5.0,  amp: 0.07,  yMin: -4.5, yMax: 2 },
      { node: "Fish_Surgeon", count: 5, size: 0.85, speed: 0.42, freq: 8.0,  amp: 0.04,  yMin: -3, yMax: 4 },
    ];


    interface FishData {
      g: THREE.Group;
      rx: number; rz: number; ang: number; spd: number;
      baseY: number; bob: number; phase: number;
      uTime: { value: number }; freq: number;
    }
    const fish: FishData[] = [];

    function addSwim(mat: THREE.Material, uTime: { value: number }, freq: number, amp: number, phase: number) {
      mat.onBeforeCompile = (shader) => {
        shader.uniforms.uTime = uTime;
        shader.vertexShader = shader.vertexShader
          .replace("#include <common>", "#include <common>\nuniform float uTime;")
          .replace(
            "#include <begin_vertex>",
            `#include <begin_vertex>
            float tw = clamp((0.30 - position.x) / 0.80, 0.0, 1.0);
            float wave = sin(position.x * 7.0 - uTime * ${freq.toFixed(2)} + ${phase.toFixed(2)});
            transformed.z += wave * ${amp.toFixed(3)} * (0.25 + tw * tw * 2.2);`
          );
      };
      mat.customProgramCacheKey = () => `swim-${freq.toFixed(2)}-${amp.toFixed(3)}-${phase.toFixed(2)}`;
    }

    gltfLoader.load("/reef_fish.glb", (fishGltf) => {
      FISH_SPECIES.forEach((sp) => {
        const template = fishGltf.scene.getObjectByName(sp.node);
        if (!template) return;
        for (let i = 0; i < sp.count; i++) {
          const instance = template.clone(true);
          instance.position.set(0, 0, 0);
          const uTime = { value: 0 };
          const phase = rng() * Math.PI * 2;
          const freq = sp.freq * (0.85 + rng() * 0.3);
          instance.traverse((child) => {
            const m = child as THREE.Mesh;
            if (!m.isMesh) return;
            m.castShadow = true;
            const mat = (m.material as THREE.MeshStandardMaterial).clone();
            if (mat.name.endsWith("_Fin")) {
              mat.transparent = true;
              mat.depthWrite = false;
              mat.side = THREE.DoubleSide;
            }
            addSwim(mat, uTime, freq, sp.amp, phase);
            m.material = mat;
          });

          const wrapper = new THREE.Group();
          wrapper.add(instance);
          wrapper.scale.setScalar(sp.size * 1.2 * (0.85 + rng() * 0.3));
          const rx = 6.2 + rng() * 3.5;
          const rz = 6.2 + rng() * 3.5;
          const ang = rng() * Math.PI * 2;
          const baseY = sp.yMin + rng() * (sp.yMax - sp.yMin);
          wrapper.position.set(rx * Math.cos(ang), baseY, rz * Math.sin(ang));
          scene.add(wrapper);
          fish.push({
            g: wrapper, rx, rz, ang,
            spd: sp.speed * (0.8 + rng() * 0.4) * (rng() < 0.5 ? 1 : -1),
            baseY, bob: rng() * Math.PI * 2, phase, uTime, freq,
          });
        }
      });
    });

    // ════════════════════════════════
    //  FIREFLY LIGHTS — drifting points of light around the crown
    // ════════════════════════════════
    // No visible bugs, just soft yellow-green lights that wander slowly and
    // flash on and off at random, like fireflies at night.
    interface FireflyData {
      glow: THREE.Sprite;
      cx: number; cy: number; cz: number; rx: number; ry: number; rz: number;
      sp: number; ph: number; period: number; offset: number;
    }
    const fireflies: FireflyData[] = [];
    const ffCanvas = document.createElement("canvas");
    ffCanvas.width = ffCanvas.height = 64;
    const ffCtx = ffCanvas.getContext("2d");
    if (ffCtx) {
      const grd = ffCtx.createRadialGradient(32, 32, 0, 32, 32, 32);
      grd.addColorStop(0.0, "rgba(250,255,200,1)");
      grd.addColorStop(0.12, "rgba(214,255,90,0.9)");
      grd.addColorStop(0.35, "rgba(170,240,60,0.25)");
      grd.addColorStop(1.0, "rgba(110,200,40,0)");
      ffCtx.fillStyle = grd;
      ffCtx.fillRect(0, 0, 64, 64);
    }
    const ffGlowTex = new THREE.CanvasTexture(ffCanvas);

    for (let i = 0; i < 24; i++) {
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({
        map: ffGlowTex, transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, opacity: 0,
      }));
      glow.scale.setScalar(0.4);
      scene.add(glow);
      // Most stay around the crown; some wander lower around the statue
      const low = i % 3 === 0;
      fireflies.push({
        glow,
        cx: 0.4 + (rng() - 0.5) * 2.5,
        cy: low ? -4 + rng() * 4 : 0.8 + rng() * 3.8,
        cz: -0.5 + (rng() - 0.5) * 2.5,
        rx: 1.5 + rng() * 3.0, ry: 0.3 + rng() * 0.6, rz: 1.2 + rng() * 2.2,
        sp: (0.03 + rng() * 0.05) * (rng() < 0.5 ? 1 : -1),
        ph: rng() * Math.PI * 2,
        period: 4.5 + rng() * 5.0,
        offset: rng() * 10,
      });
    }

    // ════════════════════════════════
    //  LOTUS, LILY PADS & THE KEY — at the foot of the statue
    // ════════════════════════════════
    gltfLoader.load("/lotus.glb", (gltf) => {
      const lotus = gltf.scene.getObjectByName("Lotus");
      const pad = gltf.scene.getObjectByName("LilyPad");
      const key = gltf.scene.getObjectByName("Key");
      const glowPetals = (o: THREE.Object3D) => o.traverse((c) => {
        const m = c as THREE.Mesh;
        if (m.isMesh) {
          const mm = (m.material as THREE.MeshStandardMaterial).clone();
          if (mm.name === "NML_Petal") {
            mm.emissive = new THREE.Color(0x3a2a2c);
            mm.emissiveIntensity = 0.6;
          }
          m.material = mm;
          m.castShadow = true;
          m.receiveShadow = true;
        }
      });
      const spots = LOTUS_SPOTS;
      spots.forEach((p) => {
        const x = Math.cos(p.a) * p.r, z = Math.sin(p.a) * p.r;
        if (pad) {
          const pd = pad.clone(true);
          glowPetals(pd);
          pd.scale.setScalar(p.pad);
          pd.rotation.y = rng() * Math.PI * 2;
          pd.position.set(x, -8.78, z);
          scene.add(pd);
        }
        if (lotus && p.flower > 0) {
          const lt = lotus.clone(true);
          glowPetals(lt);
          lt.scale.setScalar(p.flower);
          lt.rotation.y = rng() * Math.PI * 2;
          lt.position.set(x + 0.15, -8.74, z - 0.1);
          scene.add(lt);
        }
      });
      if (key) {
        const k = key.clone(true);
        glowPetals(k);
        k.rotation.set(-Math.PI / 2, 0, 0.6);   // lying on the seabed
        k.scale.setScalar(1.2);
        k.position.set(1.6, -8.8, 3.6);
        scene.add(k);
      }
    });

    // ── Fallback: legacy buildFish (never called, kept for TS type safety) ──
    function buildFish(sp: { body: number; belly: number; fin: number; stripe: number | null }): THREE.Group & { tail: THREE.Group; pL: THREE.Mesh; pR: THREE.Mesh } {
      const g = new THREE.Group() as THREE.Group & { tail: THREE.Group; pL: THREE.Mesh; pR: THREE.Mesh };

      const bodyMat = new THREE.MeshPhysicalMaterial({
        color: sp.body, roughness: 0.20, metalness: 0.05,
        clearcoat: 0.8, clearcoatRoughness: 0.08,
        emissive: new THREE.Color(sp.body).multiplyScalar(0.08),
      });
      const bellyMat = new THREE.MeshPhysicalMaterial({
        color: sp.belly, roughness: 0.25, metalness: 0.02,
        clearcoat: 0.5, clearcoatRoughness: 0.12,
      });
      const finMat = new THREE.MeshPhysicalMaterial({
        color: sp.fin, roughness: 0.30, side: THREE.DoubleSide,
        transparent: true, opacity: 0.82,
        emissive: new THREE.Color(sp.fin).multiplyScalar(0.10),
      });

      // ── BODY: extruded fish profile — looks like a fish from every angle ──────
      const profile = new THREE.Shape();
      // tail end → top back
      profile.moveTo(-2.0,  0.02);
      profile.quadraticCurveTo(-1.55,  0.60, -0.90,  0.52);
      // back top → dorsal fin base
      profile.quadraticCurveTo(-0.40,  0.48,  0.05,  0.50);
      // dorsal fin spike
      profile.lineTo( 0.10,  1.05);
      profile.lineTo( 0.55,  1.08);
      profile.lineTo( 0.65,  0.50);
      // continue to head crown
      profile.quadraticCurveTo( 1.30,  0.46,  1.95,  0.10);
      // nose tip
      profile.quadraticCurveTo( 2.12,  0.00,  1.95, -0.22);
      // belly
      profile.quadraticCurveTo( 1.20, -0.48,  0.30, -0.52);
      // pectoral fin notch
      profile.lineTo( 0.10, -0.80);
      profile.lineTo(-0.30, -0.52);
      // belly continues to tail
      profile.quadraticCurveTo(-1.10, -0.48, -1.55, -0.22);
      // lower tail lobe
      profile.quadraticCurveTo(-1.75, -0.50, -2.0, -0.02);
      profile.closePath();

      // Belly highlight sub-shape (hole acts as lighter interior)
      // We handle belly as a separate overlaid mesh instead

      const extSettings = { depth: 0.60, bevelEnabled: true, bevelSize: 0.04, bevelSegments: 2, bevelThickness: 0.04 };
      const bodyGeo = new THREE.ExtrudeGeometry(profile, extSettings);
      bodyGeo.center();
      bodyGeo.applyMatrix4(new THREE.Matrix4().makeScale(1.0, 1.0, 1.0));
      const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat);
      g.add(bodyMesh);

      // Belly highlight — lighter lower body
      const bellyProfile = new THREE.Shape();
      bellyProfile.moveTo(-1.4, -0.10);
      bellyProfile.quadraticCurveTo( 0.20, -0.48,  1.60, -0.10);
      bellyProfile.quadraticCurveTo( 0.20, -0.18, -1.4, -0.10);
      const bellyExt = { depth: 0.62, bevelEnabled: false };
      const bellyGeo = new THREE.ExtrudeGeometry(bellyProfile, bellyExt);
      bellyGeo.center();
      const bellyMesh = new THREE.Mesh(bellyGeo, bellyMat);
      g.add(bellyMesh);

      // ── TAIL GROUP — animated wag pivot ─────────────────────────────────────
      const tailGroup = new THREE.Group();
      tailGroup.position.x = -2.0;

      // Forked caudal: two triangular lobes extending from tail pivot
      const tailMat = new THREE.MeshPhysicalMaterial({
        color: sp.fin, roughness: 0.28, side: THREE.DoubleSide,
        transparent: true, opacity: 0.86,
        emissive: new THREE.Color(sp.fin).multiplyScalar(0.12),
      });
      const tailExt = { depth: 0.55, bevelEnabled: false };

      const tUp = new THREE.Shape();
      tUp.moveTo(0,  0.05); tUp.lineTo(-0.85,  0.78); tUp.lineTo(-0.65,  0.05); tUp.closePath();
      const tUpGeo = new THREE.ExtrudeGeometry(tUp, tailExt);
      tUpGeo.center();
      tailGroup.add(new THREE.Mesh(tUpGeo, tailMat));

      const tDn = new THREE.Shape();
      tDn.moveTo(0, -0.05); tDn.lineTo(-0.85, -0.78); tDn.lineTo(-0.65, -0.05); tDn.closePath();
      const tDnGeo = new THREE.ExtrudeGeometry(tDn, tailExt);
      tDnGeo.center();
      tailGroup.add(new THREE.Mesh(tDnGeo, tailMat));

      g.add(tailGroup);

      // ── PECTORAL FINS — side paddles (animated refs) ─────────────────────────
      const pShape = new THREE.Shape();
      pShape.moveTo(0, 0); pShape.quadraticCurveTo(0.50, 0.28, 0.75, 0.05);
      pShape.quadraticCurveTo(0.55, -0.12, 0, 0);
      const pExt = { depth: 0.06, bevelEnabled: false };
      const pFinGeo = new THREE.ExtrudeGeometry(pShape, pExt);
      pFinGeo.center();

      const pL = new THREE.Mesh(pFinGeo, finMat);
      pL.position.set(0.15, -0.18, 0.36);
      pL.rotation.set(0.15, 0.40, 0.20);
      g.add(pL);

      const pR = new THREE.Mesh(pFinGeo.clone(), finMat);
      pR.position.set(0.15, -0.18, -0.36);
      pR.rotation.set(-0.15, -0.40, 0.20);
      g.add(pR);

      // ── EYE ─────────────────────────────────────────────────────────────────
      const eye = new THREE.Mesh(
        new THREE.SphereGeometry(0.11, 8, 8),
        new THREE.MeshStandardMaterial({ color: 0x050505, roughness: 0.05 })
      );
      eye.position.set(1.72, 0.22, 0.28);
      g.add(eye);
      const eyeShine = new THREE.Mesh(
        new THREE.SphereGeometry(0.042, 5, 5),
        new THREE.MeshBasicMaterial({ color: 0xffffff })
      );
      eyeShine.position.set(1.82, 0.27, 0.32);
      g.add(eyeShine);

      // ── STRIPE for clownfish / banded species ────────────────────────────────
      if (sp.stripe !== null) {
        const stripeMat = new THREE.MeshStandardMaterial({ color: sp.stripe, roughness: 0.25 });
        const stripeShape = new THREE.Shape();
        stripeShape.moveTo(-0.12, -0.80); stripeShape.lineTo( 0.12, -0.80);
        stripeShape.lineTo( 0.12,  1.05); stripeShape.lineTo(-0.12,  1.05);
        stripeShape.closePath();
        const stripeExt = { depth: 0.64, bevelEnabled: false };
        const stripeGeo = new THREE.ExtrudeGeometry(stripeShape, stripeExt);
        stripeGeo.center();
        const s1 = new THREE.Mesh(stripeGeo, stripeMat);
        s1.position.x = 0.38;
        g.add(s1);
        const s2 = s1.clone();
        s2.position.x = -0.55;
        g.add(s2);
      }

      g.tail = tailGroup;
      g.pL   = pL;
      g.pR   = pR;
      return g;
    }

    // Fish are now spawned inside the gltfLoader.load('/fish.glb') callback above

    // ════════════════════════════════
    //  WATER SURFACE
    // ════════════════════════════════
    const waterGeo = new THREE.PlaneGeometry(80, 80, 48, 48);
    const water = new THREE.Mesh(waterGeo, new THREE.MeshPhysicalMaterial({
      color: 0x041828,
      roughness: 0.02, metalness: 0.0,
      transparent: true, opacity: 0.60,
      envMapIntensity: 1.8,
    }));
    water.rotation.x = -Math.PI / 2;
    water.position.y = -3.0;
    water.visible = false;
    scene.add(water);

    // ════════════════════════════════
    //  GOD RAYS — animated light shafts
    // ════════════════════════════════
    interface RayData {
      mesh: THREE.Mesh;
      mat: THREE.MeshBasicMaterial;
      baseX: number; baseZ: number;
      phase: number; freq: number;
      peakOpacity: number; tiltZ: number; tiltY: number;
    }
    const rays: RayData[] = [];
    for (let ri = 0; ri < 12; ri++) {
      const w = 0.18 + rng() * 0.45;
      const rayGeo = new THREE.PlaneGeometry(w, 24 + rng() * 6);
      const mat = new THREE.MeshBasicMaterial({
        color: 0xbfe8d8,
        transparent: true,
        opacity: 0,
        side: THREE.DoubleSide,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      });
      const ray = new THREE.Mesh(rayGeo, mat);
      const bx = -6 + rng() * 12;
      const bz = -5 + rng() * 10;
      ray.position.set(bx, 4.0, bz);
      const tiltZ = (rng() - 0.5) * 0.30;
      const tiltY = rng() * Math.PI;
      ray.rotation.set(0, tiltY, tiltZ);
      scene.add(ray);
      rays.push({
        mesh: ray, mat,
        baseX: bx, baseZ: bz,
        phase: rng() * Math.PI * 2,
        freq: 0.18 + rng() * 0.45,    // how fast it pulses
        peakOpacity: 0.004 + rng() * 0.01,
        tiltZ, tiltY,
      });
    }

    // ════════════════════════════════
    //  RISING BUBBLES
    // ════════════════════════════════
    const PC = 1200;
    const pPos = new Float32Array(PC * 3);
    const pVel = new Float32Array(PC);
    const pWobble = new Float32Array(PC); // horizontal wobble phase
    for (let i = 0; i < PC; i++) {
      const r = 1.5 + rng() * 15, th = rng() * Math.PI * 2;
      pPos[i * 3]     = Math.cos(th) * r;
      pPos[i * 3 + 1] = -8 + rng() * 24;
      pPos[i * 3 + 2] = Math.sin(th) * r;
      pVel[i]     = 0.004 + rng() * 0.006;
      pWobble[i]  = rng() * Math.PI * 2;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
    const pMat = new THREE.PointsMaterial({
      color: 0xc8e8ff,      // pale silver-blue bubbles
      size: 0.045,
      transparent: true, opacity: 0.30,
      blending: THREE.AdditiveBlending,
      depthWrite: false, sizeAttenuation: true,
    });
    const particles = new THREE.Points(pGeo, pMat);
    scene.add(particles);

    // Fine sediment — very small, barely visible drifting dust
    const SC = 500;
    const sPos = new Float32Array(SC * 3);
    for (let i = 0; i < SC; i++) {
      sPos[i * 3]     = (rng() - 0.5) * 28;
      sPos[i * 3 + 1] = -6 + rng() * 14;
      sPos[i * 3 + 2] = (rng() - 0.5) * 28;
    }
    const sGeo = new THREE.BufferGeometry();
    sGeo.setAttribute("position", new THREE.BufferAttribute(sPos, 3));
    const sediment = new THREE.Points(sGeo, new THREE.PointsMaterial({
      color: 0x8090a0, size: 0.022, transparent: true, opacity: 0.18,
      blending: THREE.AdditiveBlending, depthWrite: false, sizeAttenuation: true,
    }));
    scene.add(sediment);

    // Interior sparkles
    const IPC = 280;
    const ipPos = new Float32Array(IPC * 3);
    for (let i = 0; i < IPC; i++) {
      const r = rng() * 1.55, th = rng() * Math.PI * 2, ph = rng() * Math.PI;
      ipPos[i * 3]     = r * Math.sin(ph) * Math.cos(th);
      ipPos[i * 3 + 1] = 0.6 + r * Math.sin(ph) * Math.sin(th) * 0.5;
      ipPos[i * 3 + 2] = r * Math.cos(ph);
    }
    const ipGeo = new THREE.BufferGeometry();
    ipGeo.setAttribute("position", new THREE.BufferAttribute(ipPos, 3));
    const ipMat = new THREE.PointsMaterial({
      color: 0xc0ffee, size: 0.038, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false, sizeAttenuation: true,
    });
    scene.add(new THREE.Points(ipGeo, ipMat));

    // ════════════════════════════════
    //  CAMERA SPLINE
    // ════════════════════════════════
    const posSpline  = new THREE.CatmullRomCurve3(KF.map(k => new THREE.Vector3(k.p[0], k.p[1], k.p[2])));
    const lookSpline = new THREE.CatmullRomCurve3(KF.map(k => new THREE.Vector3(k.l[0], k.l[1], k.l[2])));
    posSpline.tension = lookSpline.tension = 0.42;
    const tArr = KF.map(k => k.t);

    function scrollToSpline(st: number): number {
      for (let i = 0; i < tArr.length - 1; i++) {
        if (st >= tArr[i] && st <= tArr[i + 1])
          return (i + (st - tArr[i]) / (tArr[i + 1] - tArr[i])) / (tArr.length - 1);
      }
      return st >= 1 ? 1 : 0;
    }

    let targetT = 0, smoothT = 0;
    const lookTarget = new THREE.Vector3(0, 0.5, 0);

    // Soft sigmoid-like ramp: 0→1 over [lo, hi]
    function softRamp(val: number, lo: number, hi: number): number {
      if (val <= lo) return 0;
      if (val >= hi) return 1;
      const t = (val - lo) / (hi - lo);
      // smoothstep: 3t²-2t³
      return t * t * (3 - 2 * t);
    }

    function applyScroll(st: number) {
      SECTIONS.forEach(([id, s, e, di]) => {
        const span = e - s;
        const fadeW = Math.min(span * 0.18, 0.04);

        // Sections that open at scroll=0 are considered "already arrived" —
        // skip the fade-in ramp so they appear fully visible on page load.
        const fadeIn  = s === 0 ? 1 : softRamp(st, s, s + fadeW);
        const fadeOut = softRamp(st, e - fadeW, e);
        const opacity = fadeIn * (1 - fadeOut);
        // Vertical lift: section starts 16px low, arrives at 0 when fully in
        const ty = (1 - fadeIn) * 16;

        const el = document.getElementById(id);
        if (el) {
          el.style.setProperty("--sect-opacity", opacity.toFixed(4));
          el.style.setProperty("--sect-ty", `${ty.toFixed(2)}px`);
          // Toggle .on when past the fade-in threshold
          // (drives child stagger animations via CSS)
          const midStart = s === 0 ? s : s + span * 0.18;
          const midEnd   = e - span * 0.18;
          el.classList.toggle("on", st >= midStart && st <= midEnd);
        }
        document.querySelector(`[data-s="${di}"]`)?.classList.toggle("on", st >= s && st <= e);
      });
      // Highlight the nav link for the section currently on screen
      // (ranges overlap near the end, so the later section wins)
      let activeIdx = -1;
      SECTIONS.forEach(([, s, e, di]) => { if (st >= s && st <= e) activeIdx = di; });
      document.querySelectorAll<HTMLElement>("#nav [data-section]").forEach((a) => {
        const name = a.dataset.section || "";
        a.classList.toggle("active", name !== "top" && NAV_KEYS[name] === activeIdx);
      });
      document.getElementById("nav")?.classList.toggle("show", st > 0.04);
      document.getElementById("dots")?.classList.toggle("show", st > 0.04);
      if (st > 0.03) document.getElementById("scroll-hint")?.classList.add("hide");

      const iIn  = Math.max(0, Math.min(1, (st - 0.56) / 0.10));
      const iOut = Math.max(0, Math.min(1, (0.78 - st) / 0.08));
      const iAmt = iIn * iOut;
      interiorPt.intensity       = iAmt * 24;
      ipMat.opacity              = iAmt * 0.90;
      innerMat.emissiveIntensity = 0.5 + iAmt * 5.0;
      // Cracked-head interior glow swells as the camera steps inside the light
      headGlowMats.forEach(m => { m.emissiveIntensity = 2.2 + iAmt * 2.5; });
      renderer.toneMappingExposure          = 0.90 + iAmt * 1.20;
      // Base density 0.055; interior glow section thins fog to ~0.033 at peak
      (scene.fog as THREE.FogExp2).density  = 0.055 - iAmt * 0.022;
      bloom.strength                        = 0.85 + iAmt * 1.20;
    }

    const handleScroll = () => {
      const maxScroll = document.body.scrollHeight - window.innerHeight;
      targetT = Math.max(0, Math.min(1, window.scrollY / maxScroll));
    };
    window.addEventListener("scroll", handleScroll);

    // Scroll to a section's resting point. Smooth for clicks; instant for
    // deep links on load, so the camera doesn't fly through the whole scene.
    function goToSection(si: number, smooth: boolean) {
      const sec = SECTIONS[si];
      if (!sec) return;
      const t = sec[1] === 0 ? 0 : (sec[1] + sec[2]) / 2;
      const top = t * (document.body.scrollHeight - window.innerHeight);
      window.scrollTo({ top, behavior: smooth ? "smooth" : "auto" });
      if (!smooth) { targetT = t; smoothT = t; }
    }

    document.querySelectorAll<HTMLElement>(".dot").forEach((dot) => {
      dot.addEventListener("click", () => goToSection(parseInt(dot.dataset.s || "0"), true));
    });

    // Nav links with data-section scroll within the scene instead of jumping
    const handleNavClick = (ev: MouseEvent) => {
      const link = (ev.target as HTMLElement).closest<HTMLElement>("[data-section]");
      const name = link?.dataset.section;
      if (!name || NAV_KEYS[name] === undefined) return;
      ev.preventDefault();
      goToSection(NAV_KEYS[name], true);
      history.replaceState(null, "", name === "top" ? location.pathname : `#${name}`);
    };
    document.addEventListener("click", handleNavClick);

    // Deep link, e.g. /#tour from another page or a shared URL
    const initialSection = NAV_KEYS[location.hash.slice(1)];
    if (initialSection !== undefined) requestAnimationFrame(() => goToSection(initialSection, false));

    const loadEl = document.getElementById("loading");
    if (loadEl) setTimeout(() => loadEl.classList.add("out"), 1000);

    // ════════════════════════════════
    //  ANIMATION LOOP
    // ════════════════════════════════
    let raf: number;

    function animate() {
      raf = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      // Adaptive scroll lerp: fast when far, gentle when close — cinematic glide
      const scrollDelta = Math.abs(targetT - smoothT);
      const scrollLerp  = scrollDelta > 0.12 ? 0.072 : 0.036;
      smoothT += (targetT - smoothT) * scrollLerp;
      applyScroll(smoothT);

      // Camera — slightly slower lerp for a more cinematic floating feel
      const sp = scrollToSpline(smoothT);
      camera.position.lerp(posSpline.getPoint(sp), 0.055);
      lookTarget.lerp(lookSpline.getPoint(sp), 0.048);
      camera.lookAt(lookTarget);

      // Lantern flicker — layered sines for irregular flame-like quality
      const flicker = Math.sin(t * 3.1) * 0.35 + Math.sin(t * 7.3) * 0.18 + Math.sin(t * 13.7) * 0.08;
      bulbPt.intensity = 14 + flicker * 4;

      // Lantern sway — slow pendulum drift as if pushed by underwater current
      if (lanternGroup) {
        lanternGroup.rotation.z = Math.sin(t * 0.35) * 0.07 + Math.sin(t * 0.68) * 0.03;
        lanternGroup.rotation.x = Math.cos(t * 0.27) * 0.04 + Math.cos(t * 0.55) * 0.02;
        // Sway position slightly so the light casts moving shadows
        lanternGroup.position.x = Math.sin(t * 0.35) * 0.18;
        lanternGroup.position.z = Math.cos(t * 0.27) * 0.14;
        bulbPt.position.x = lanternGroup.position.x;
        bulbPt.position.z = lanternGroup.position.z;
      }
      // Broken ceramic shards drift gently around the cracked crown
      if (headShards) {
        const shards = headShards as THREE.Object3D;
        shards.position.y = Math.sin(t * 0.45) * 0.05;
        shards.rotation.y = Math.sin(t * 0.21) * 0.015;
      }

      // Chain follows lantern sway at reduced amplitude
      chainGroup.rotation.z = Math.sin(t * 0.35) * 0.035;
      chainGroup.rotation.x = Math.cos(t * 0.27) * 0.022;

      // Caustic drift — 6 roving light patches simulating filtered surface ripple
      causticA.position.set( 4 + Math.sin(t * 0.58) * 3.5,  2 + Math.sin(t * 0.32) * 1.2,  6 + Math.cos(t * 0.42) * 2.5);
      causticB.position.set(-5 + Math.cos(t * 0.51) * 3.0,  3 + Math.sin(t * 0.44) * 0.8,  5 + Math.sin(t * 0.67) * 2.2);
      causticC.position.set( Math.sin(t * 0.37) * 4.2,      1 + Math.cos(t * 0.29) * 1.0,  2 + Math.cos(t * 0.55) * 3.0);
      causticD.position.set( 6 + Math.cos(t * 0.43) * 2.8, -2 + Math.sin(t * 0.61) * 0.9, -3 + Math.sin(t * 0.38) * 2.0);
      causticE.position.set(-4 + Math.sin(t * 0.66) * 2.5, -1 + Math.cos(t * 0.48) * 0.7, -4 + Math.cos(t * 0.52) * 2.4);
      causticF.position.set( 2 + Math.cos(t * 0.35) * 3.2,  4 + Math.sin(t * 0.27) * 1.1, -6 + Math.sin(t * 0.72) * 1.8);

      // God ray beams — each pulses independently at its own frequency & phase
      rays.forEach(r => {
        // Smooth sinusoidal pulse — clamp to 0 so rays fully disappear between flashes
        const pulse = Math.max(0, Math.sin(t * r.freq + r.phase));
        // Slow horizontal drift so the beam wanders slightly
        r.mesh.position.x = r.baseX + Math.sin(t * 0.12 + r.phase) * 1.4;
        r.mesh.position.z = r.baseZ + Math.cos(t * 0.09 + r.phase) * 1.0;
        r.mat.opacity = pulse * pulse * r.peakOpacity;  // squared = sharper flash onset
      });

      // Water ripple
      const wVerts = waterGeo.attributes.position.array as Float32Array;
      for (let wi = 0; wi < wVerts.length; wi += 3) {
        const wx = wVerts[wi], wz = wVerts[wi + 2];
        wVerts[wi + 1] = Math.sin(wx * 0.30 + t * 0.55) * 0.06
                       + Math.cos(wz * 0.25 + t * 0.48) * 0.04
                       + Math.sin((wx + wz) * 0.18 + t * 0.72) * 0.03;
      }
      waterGeo.attributes.position.needsUpdate = true;
      waterGeo.computeVertexNormals();

      // Fish — orbit, face the direction of travel, body wave in the shader
      fish.forEach(f => {
        f.ang += f.spd * 0.011;
        f.g.position.set(
          f.rx * Math.cos(f.ang),
          f.baseY + Math.sin(t * 0.55 + f.bob) * 0.35,
          f.rz * Math.sin(f.ang)
        );
        const dir = f.spd > 0 ? 1 : -1;
        const vx = -f.rx * Math.sin(f.ang) * dir;
        const vz =  f.rz * Math.cos(f.ang) * dir;
        f.g.rotation.y = Math.atan2(-vz, vx);
        f.g.rotation.z = Math.cos(t * 0.55 + f.bob) * 0.08;   // pitch with the bob
        f.uTime.value = t;
      });

      // Firefly lights — slow meandering drift; invisible most of the time, then a
      // short flash (sometimes a double flash) that rises slightly as it glows.
      fireflies.forEach((f, i) => {
        const a = t * f.sp + f.ph;
        const ph = ((t + f.offset) % f.period) / f.period;
        const flashLen = 0.5 / f.period;               // ~0.5 s flash
        const dbl = i % 3 === 1;                       // some double-flash
        let pulse = 0;
        if (ph < flashLen) pulse = Math.sin((ph / flashLen) * Math.PI);
        else if (dbl && ph > flashLen * 1.6 && ph < flashLen * 2.4)
          pulse = 0.8 * Math.sin(((ph - flashLen * 1.6) / (flashLen * 0.8)) * Math.PI);
        pulse = pulse * pulse;                         // quick rise, quick fade
        const lift = ph < flashLen * 2.5 ? Math.sin(Math.min(1, ph / (flashLen * 2.5)) * Math.PI) * 0.18 : 0;
        const x = f.cx + Math.cos(a) * f.rx + Math.sin(t * 0.37 + f.ph * 3) * 0.4;
        const y = f.cy + Math.sin(t * 0.23 + f.ph) * f.ry + lift;
        const z = f.cz + Math.sin(a) * f.rz + Math.cos(t * 0.31 + f.ph * 2) * 0.4;
        f.glow.position.set(x, y, z);
        (f.glow.material as THREE.SpriteMaterial).opacity = pulse;
        f.glow.scale.setScalar(0.15 + pulse * 0.4);
      });



      // Rising bubbles with horizontal wobble
      const ppa = pGeo.attributes.position.array as Float32Array;
      for (let i = 0; i < PC; i++) {
        ppa[i * 3]     += Math.sin(t * 0.8 + pWobble[i]) * 0.003;
        ppa[i * 3 + 1] += pVel[i];
        if (ppa[i * 3 + 1] > 16) ppa[i * 3 + 1] = -8;
      }
      pGeo.attributes.position.needsUpdate = true;

      // Sediment drift
      const spa = sGeo.attributes.position.array as Float32Array;
      for (let i = 0; i < SC; i++) {
        spa[i * 3]     += Math.sin(t * 0.25 + i * 0.4) * 0.001;
        spa[i * 3 + 1] -= 0.0005;
        if (spa[i * 3 + 1] < -6.5) spa[i * 3 + 1] = 7.5;
      }
      sGeo.attributes.position.needsUpdate = true;

      composer.render();
    }

    animate();

    const handleResize = () => {
      W = window.innerWidth; H = window.innerHeight;
      camera.aspect = W / H;
      camera.fov = fovForAspect(W / H);
      camera.updateProjectionMatrix();
      renderer.setSize(W, H);
      composer.setSize(W, H);
      bloom.setSize(W, H);
    };
    window.addEventListener("resize", handleResize);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", handleScroll);
      window.removeEventListener("resize", handleResize);
      document.removeEventListener("click", handleNavClick);
      renderer.dispose();
      composer.dispose();
    };
  }, []);

  return <canvas ref={canvasRef} style={{ position: "fixed", inset: 0, zIndex: 0 }} />;
}
