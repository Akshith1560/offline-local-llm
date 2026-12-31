"use strict";
(function () {
    const cv = document.getElementById("wave-cv"), ctx = cv.getContext("2d");
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let spd = 42, amp = 0.6;
    cv.onpointermove = (e) => {
        const r = cv.getBoundingClientRect();
        amp = 0.35 + (1 - (e.clientY - r.top) / r.height) * 0.9;
    };
    document.getElementById("spd").oninput = (e) => {
        spd = +e.target.value;
        document.getElementById("spd-v").textContent = String(spd);
        document.getElementById("tok-s").textContent = spd + " t/s";
    };
    document.getElementById("ctx").oninput = (e) => {
        const v = +e.target.value;
        document.getElementById("ctx-v").textContent = String(v);
        document.getElementById("ctx-used").textContent =
            (v / 1000).toFixed(1) + "k";
    };
    document.getElementById("gap-btn").onclick = (e) => {
        const on = e.currentTarget.getAttribute("aria-pressed") !==
            "true";
        e.currentTarget.setAttribute("aria-pressed", String(on));
        e.currentTarget.textContent = on
            ? "Locked"
            : "Review";
        document.getElementById("gap-state").textContent = on
            ? "Strictly offline (local embeddings)"
            : "Air-gap reminder active (still 0 egress in demo)";
    };
    function draw(now) {
        const t = (reduced ? 0 : now / 1000) * (spd / 42);
        ctx.fillStyle = "rgba(4,6,14,.28)";
        ctx.fillRect(0, 0, cv.width, cv.height);
        for (let w = 0; w < 4; w++) {
            ctx.strokeStyle =
                w % 2
                    ? `rgba(167,139,250,${0.45 + w * 0.1})`
                    : `rgba(34,211,238,${0.5 + w * 0.1})`;
            ctx.lineWidth = 2.2;
            ctx.beginPath();
            for (let x = 0; x <= cv.width; x += 6) {
                const env = Math.sin((x / cv.width) * Math.PI);
                const y = cv.height / 2 +
                    Math.sin(x * 0.015 + t * 3 + w * 0.9) *
                        Math.cos(x * 0.008 - t * 1.6) *
                        78 *
                        amp *
                        env;
                if (x === 0)
                    ctx.moveTo(x, y);
                else
                    ctx.lineTo(x, y);
            }
            ctx.stroke();
        }
        requestAnimationFrame(draw);
    }
    requestAnimationFrame(draw);
})();
