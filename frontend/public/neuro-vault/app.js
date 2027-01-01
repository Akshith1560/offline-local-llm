"use strict";
(() => {
    const SERIES = {
        Dashboard: [28, 25, 26, 22, 23, 21, 20, 22, 19, 21],
        "Audit Activity": [14, 18, 12, 16, 11, 15, 10, 12, 9, 10],
        "Model Weights": [36, 34, 33, 31, 30, 29, 28, 28, 27, 26],
        "Air-Gap Lock": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        Benchmarks: [41, 39, 44, 42, 46, 45, 48, 43, 47, 49],
        "Context Index": [18, 20, 19, 21, 17, 16, 18, 15, 14, 15],
    };
    const title = document.getElementById("viewTitle");
    const avgMs = document.getElementById("avgMs");
    const canvas = document.getElementById("trendChart");
    const ctx = canvas.getContext("2d");
    function drawChart(name) {
        const pts = SERIES[name] || SERIES.Dashboard;
        const avg = pts.reduce((a, b) => a + b, 0) / pts.length;
        avgMs.textContent =
            name === "Air-Gap Lock"
                ? "0.0 B egress"
                : name === "Benchmarks"
                    ? `${avg.toFixed(1)} tok/s`
                    : `${avg.toFixed(1)} ms / tok`;
        const max = Math.max(...pts, 10);
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        // Track lines
        ctx.strokeStyle = "rgba(109,120,139,.18)";
        ctx.lineWidth = 1;
        for (let y = 26; y <= 166; y += 35) {
            ctx.beginPath();
            ctx.moveTo(20, y);
            ctx.lineTo(canvas.width - 16, y);
            ctx.stroke();
        }
        const stepX = (canvas.width - 48) / (pts.length - 1);
        const coords = pts.map((v, i) => [
            24 + i * stepX,
            162 - (v / (max * 1.15)) * 130,
        ]);
        ctx.beginPath();
        coords.forEach(([x, y], i) => i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
        ctx.strokeStyle = name === "Air-Gap Lock" ? "#10b981" : "#3b82f6";
        ctx.lineWidth = 3.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.stroke();
        coords.forEach(([x, y]) => {
            ctx.beginPath();
            ctx.arc(x, y, 5, 0, Math.PI * 2);
            ctx.fillStyle = "#e6eaf0";
            ctx.fill();
            ctx.lineWidth = 2.5;
            ctx.strokeStyle = name === "Air-Gap Lock" ? "#10b981" : "#3b82f6";
            ctx.stroke();
        });
    }
    document.querySelectorAll(".nav-item").forEach((btn) => {
        btn.addEventListener("click", () => {
            document
                .querySelectorAll(".nav-item")
                .forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            const v = btn.dataset.view;
            if (!Object.hasOwn(SERIES, v))
                return;
            title.textContent = v;
            drawChart(v);
        });
    });
    drawChart("Dashboard");
})();
