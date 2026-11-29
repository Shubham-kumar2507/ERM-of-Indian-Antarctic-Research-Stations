/* AntarcticaMS — Aurora Shader, 3D Antarctica Globe, ECharts, and AI Copilot */

(function () {
    "use strict";

    // 1. Aurora Borealis / Australis Background Canvas
    function initAurora() {
        const canvas = document.getElementById("aurora-canvas");
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        let w = (canvas.width = window.innerWidth);
        let h = (canvas.height = window.innerHeight);
        let t = 0;

        window.addEventListener("resize", () => {
            w = canvas.width = window.innerWidth;
            h = canvas.height = window.innerHeight;
        });

        function render() {
            t += 0.008;
            ctx.clearRect(0, 0, w, h);

            const bands = [
                { y: h * 0.18, amp: 45, freq: 0.003, c1: "rgba(57,255,156,0.14)", c2: "rgba(0,229,255,0.0)" },
                { y: h * 0.28, amp: 55, freq: 0.0022, c1: "rgba(0,229,255,0.12)", c2: "rgba(57,255,156,0.0)" },
            ];
            for (let b = 0; b < bands.length; b++) {
                const band = bands[b];
                const grad = ctx.createLinearGradient(0, band.y - 120, 0, band.y + 180);
                grad.addColorStop(0, band.c2);
                grad.addColorStop(0.5, band.c1);
                grad.addColorStop(1, band.c2);
                ctx.fillStyle = grad;
                ctx.beginPath();
                ctx.moveTo(0, band.y + 200);
                for (let x = 0; x <= w; x += 28) {
                    const wave =
                        Math.sin(x * band.freq + t + b * 2) * band.amp +
                        Math.cos(x * band.freq * 0.6 - t * 0.7) * (band.amp * 0.5);
                    ctx.lineTo(x, band.y + wave);
                }
                ctx.lineTo(w, band.y + 240);
                ctx.closePath();
                ctx.fill();
            }
            requestAnimationFrame(render);
        }
        render();
    }

    // 2. Interactive 3D Antarctica Globe (pure Canvas 3D sphere + South Pole focus, works 100% offline)
    window.initAntarcticaGlobe = function (containerId, markers) {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = "";
        const canvas = document.createElement("canvas");
        canvas.style.width = "100%";
        canvas.style.height = "100%";
        canvas.style.cursor = "grab";
        container.appendChild(canvas);

        const ctx = canvas.getContext("2d");
        let rotLon = 35; // Center between Maitri (11.7E) and Bharati (76.2E)
        let rotLat = -72; // Focus on Antarctica
        let dragging = false;
        let lastX = 0;
        let lastY = 0;
        let autoSpin = true;

        function resize() {
            const rect = container.getBoundingClientRect();
            canvas.width = Math.max(rect.width, 280);
            canvas.height = Math.max(rect.height, 260);
        }
        resize();
        window.addEventListener("resize", resize);

        canvas.addEventListener("mousedown", (e) => {
            dragging = true;
            autoSpin = false;
            lastX = e.clientX;
            lastY = e.clientY;
            canvas.style.cursor = "grabbing";
        });
        window.addEventListener("mouseup", () => {
            dragging = false;
            canvas.style.cursor = "grab";
        });
        window.addEventListener("mousemove", (e) => {
            if (!dragging) return;
            rotLon += (e.clientX - lastX) * 0.4;
            rotLat = Math.max(-89, Math.min(-20, rotLat + (e.clientY - lastY) * 0.35));
            lastX = e.clientX;
            lastY = e.clientY;
        });

        // Simplified Antarctic coastline polygon (lat, lon)
        const antarcticaCoast = [
            [-69.0, 0], [-70.5, 12], [-69.5, 25], [-68.0, 42], [-67.5, 60],
            [-69.4, 76], [-66.5, 95], [-66.0, 115], [-66.5, 138], [-71.0, 168],
            [-77.5, 166], [-78.5, 195], [-74.5, 225], [-73.0, 260], [-65.0, 296],
            [-63.5, 303], [-72.0, 312], [-76.0, 325], [-75.5, 345], [-69.0, 360]
        ];

        function project(lat, lon, r, cx, cy) {
            const phi = (lat * Math.PI) / 180;
            const lam = ((lon - rotLon) * Math.PI) / 180;
            const phi0 = (rotLat * Math.PI) / 180;

            const cosc =
                Math.sin(phi0) * Math.sin(phi) +
                Math.cos(phi0) * Math.cos(phi) * Math.cos(lam);
            const x = r * Math.cos(phi) * Math.sin(lam);
            const y =
                r *
                (Math.cos(phi0) * Math.sin(phi) -
                    Math.sin(phi0) * Math.cos(phi) * Math.cos(lam));
            return { x: cx + x, y: cy - y, visible: cosc > 0 };
        }

        let pulse = 0;
        function draw() {
            pulse += 0.05;
            if (autoSpin) rotLon = (rotLon + 0.14) % 360;

            const w = canvas.width;
            const h = canvas.height;
            const cx = w / 2;
            const cy = h / 2;
            const r = Math.min(w, h) * 0.42;

            ctx.clearRect(0, 0, w, h);

            // Outer atmosphere glow
            const glow = ctx.createRadialGradient(cx, cy, r * 0.78, cx, cy, r * 1.18);
            glow.addColorStop(0, "rgba(0, 229, 255, 0.14)");
            glow.addColorStop(1, "rgba(0, 229, 255, 0.0)");
            ctx.fillStyle = glow;
            ctx.beginPath();
            ctx.arc(cx, cy, r * 1.18, 0, Math.PI * 2);
            ctx.fill();

            // Sphere base
            const sphereGrad = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r);
            sphereGrad.addColorStop(0, "#0C1E3E");
            sphereGrad.addColorStop(1, "#030814");
            ctx.fillStyle = sphereGrad;
            ctx.beginPath();
            ctx.arc(cx, cy, r, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = "rgba(0, 229, 255, 0.45)";
            ctx.lineWidth = 1.5;
            ctx.stroke();

            // Lat/Lon graticule
            ctx.strokeStyle = "rgba(125, 211, 252, 0.14)";
            ctx.lineWidth = 0.8;
            for (let lat = -80; lat <= 0; lat += 20) {
                ctx.beginPath();
                let started = false;
                for (let lon = 0; lon <= 360; lon += 10) {
                    const p = project(lat, lon, r, cx, cy);
                    if (p.visible) {
                        if (!started) { ctx.moveTo(p.x, p.y); started = true; }
                        else ctx.lineTo(p.x, p.y);
                    } else started = false;
                }
                ctx.stroke();
            }
            for (let lon = 0; lon < 360; lon += 30) {
                ctx.beginPath();
                let started = false;
                for (let lat = -88; lat <= 20; lat += 6) {
                    const p = project(lat, lon, r, cx, cy);
                    if (p.visible) {
                        if (!started) { ctx.moveTo(p.x, p.y); started = true; }
                        else ctx.lineTo(p.x, p.y);
                    } else started = false;
                }
                ctx.stroke();
            }

            // Antarctica ice continent polygon
            ctx.beginPath();
            let firstPt = null;
            antarcticaCoast.forEach(([lat, lon]) => {
                const p = project(lat, lon, r, cx, cy);
                if (p.visible) {
                    if (!firstPt) { ctx.moveTo(p.x, p.y); firstPt = p; }
                    else ctx.lineTo(p.x, p.y);
                }
            });
            ctx.closePath();
            ctx.fillStyle = "rgba(125, 211, 252, 0.22)";
            ctx.fill();
            ctx.strokeStyle = "rgba(0, 229, 255, 0.65)";
            ctx.lineWidth = 1.4;
            ctx.stroke();

            // South Pole reticle
            const sp = project(-90, 0, r, cx, cy);
            if (sp.visible) {
                ctx.fillStyle = "rgba(255,255,255,0.6)";
                ctx.font = "10px 'JetBrains Mono', monospace";
                ctx.fillText("90°S", sp.x + 6, sp.y + 3);
            }

            // Plot stations & field parties
            (markers || []).forEach((m) => {
                const p = project(m.lat, m.lon, r, cx, cy);
                if (!p.visible) return;
                const isStation = m.type === "station";
                const color = m.alerts > 0 || m.status === "overdue"
                    ? "#EF4444"
                    : (isStation ? "#00E5FF" : "#39FF9C");

                // Pulse ring
                const ringR = (isStation ? 10 : 7) + Math.sin(pulse) * 3;
                ctx.strokeStyle = color;
                ctx.globalAlpha = 0.45;
                ctx.lineWidth = 1.5;
                ctx.beginPath();
                ctx.arc(p.x, p.y, ringR, 0, Math.PI * 2);
                ctx.stroke();
                ctx.globalAlpha = 1.0;

                // Core dot
                ctx.fillStyle = color;
                ctx.beginPath();
                ctx.arc(p.x, p.y, isStation ? 5 : 3.5, 0, Math.PI * 2);
                ctx.fill();

                // Label
                ctx.font = isStation ? "bold 11px 'Orbitron', sans-serif" : "10px 'JetBrains Mono', monospace";
                ctx.fillStyle = "#E2F1FF";
                ctx.fillText(m.name, p.x + 11, p.y + 4);
            });

            requestAnimationFrame(draw);
        }
        draw();
    };

    // 3. Lightweight offline-safe line/bar chart renderer (uses ECharts if loaded, Canvas fallback otherwise)
    window.renderPolarChart = function (containerId, labels, seriesList) {
        const el = document.getElementById(containerId);
        if (!el) return;
        if (window.echarts) {
            const chart = window.echarts.init(el);
            chart.setOption({
                backgroundColor: "transparent",
                tooltip: { trigger: "axis" },
                legend: { textStyle: { color: "#7DD3FC" } },
                grid: { left: 42, right: 16, top: 32, bottom: 28 },
                xAxis: {
                    type: "category",
                    data: labels,
                    axisLine: { lineStyle: { color: "rgba(0,229,255,0.3)" } },
                    axisLabel: { color: "#7B93B2", fontSize: 10 },
                },
                yAxis: {
                    type: "value",
                    splitLine: { lineStyle: { color: "rgba(0,229,255,0.08)" } },
                    axisLabel: { color: "#7B93B2", fontSize: 10 },
                },
                series: seriesList.map((s) => ({
                    name: s.name,
                    type: s.type || "line",
                    smooth: true,
                    data: s.data,
                    itemStyle: { color: s.color || "#00E5FF" },
                    areaStyle: s.area ? { color: "rgba(0,229,255,0.12)" } : undefined,
                })),
            });
            window.addEventListener("resize", () => chart.resize());
            return;
        }

        // Pure Canvas fallback for offline satellite mode
        el.innerHTML = "";
        const canvas = document.createElement("canvas");
        canvas.width = el.clientWidth || 520;
        canvas.height = el.clientHeight || 220;
        el.appendChild(canvas);
        const ctx = canvas.getContext("2d");
        const pad = 34;
        const w = canvas.width - pad * 2;
        const h = canvas.height - pad * 1.6;
        const allVals = seriesList.flatMap((s) => s.data);
        const minV = Math.min(0, ...(allVals.length ? allVals : [0]));
        const maxV = Math.max(10, ...(allVals.length ? allVals : [100]));

        ctx.strokeStyle = "rgba(0,229,255,0.2)";
        ctx.beginPath();
        ctx.moveTo(pad, 14);
        ctx.lineTo(pad, 14 + h);
        ctx.lineTo(pad + w, 14 + h);
        ctx.stroke();

        seriesList.forEach((s) => {
            if (!s.data.length) return;
            ctx.strokeStyle = s.color || "#00E5FF";
            ctx.lineWidth = 2;
            ctx.beginPath();
            s.data.forEach((val, idx) => {
                const x = pad + (idx / Math.max(s.data.length - 1, 1)) * w;
                const y = 14 + h - ((val - minV) / Math.max(maxV - minV, 1)) * h;
                if (idx === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            });
            ctx.stroke();
        });
    };

    // 4. UTC & Station Clock
    function initClock() {
        const el = document.getElementById("hud-utc-clock");
        if (!el) return;
        const tick = () => {
            const now = new Date();
            el.textContent = now.toISOString().replace("T", " ").slice(0, 19) + " UTC";
        };
        tick();
        setInterval(tick, 1000);
    }

    // 5. GSAP subtle card entrance when online
    function initAnimations() {
        if (window.gsap) {
            window.gsap.from(".hud-card", {
                duration: 0.45,
                y: 12,
                opacity: 0,
                stagger: 0.04,
                ease: "power2.out",
                clearProps: "transform",
            });
        }
    }

    document.addEventListener("DOMContentLoaded", () => {
        initAurora();
        initClock();
        initAnimations();
    });
    document.body && document.body.addEventListener("htmx:afterSwap", () => {
        initClock();
    });
})();
