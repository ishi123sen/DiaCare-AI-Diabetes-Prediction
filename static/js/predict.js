/* DiaCare — Prediction Page JS */

// Input validation ranges
const ranges = {
  pregnancies:   { min: 0, max: 17,  warn: "Unusual value — typical range is 0–17." },
  glucose:       { min: 70, max: 300, warn: "Value below typical minimum. Normal fasting glucose is 70+ mg/dL." },
  bloodpressure: { min: 40, max: 180, warn: "Please verify — typical diastolic BP is 60–120 mmHg." },
  skinthickness: { min: 0, max: 100,  warn: "Unusually high skin thickness. Please double-check." },
  insulin:       { min: 0, max: 900,  warn: "Very high insulin level — please verify the value." },
  bmi:           { min: 10, max: 70,  warn: "BMI outside typical human range. Please re-enter." },
  dpf:           { min: 0.05, max: 3, warn: "DPF outside typical range (0.08–2.5). Please verify." },
  age:           { min: 1, max: 120,  warn: "Please enter a valid age between 1 and 120." },
};

// Live validation
Object.keys(ranges).forEach(field => {
  const input = document.getElementById(field);
  if (!input) return;
  input.addEventListener("input", () => validateField(field, input));
});

function validateField(field, input) {
  const val = parseFloat(input.value);
  const warn = document.getElementById("warn_" + field);
  const r = ranges[field];
  if (!warn) return;
  if (isNaN(val)) { warn.textContent = ""; input.classList.remove("input-warn-field","input-valid"); return; }
  if (val < r.min || val > r.max) {
    warn.textContent = "⚠ " + r.warn;
    input.classList.add("input-warn-field"); input.classList.remove("input-valid");
  } else {
    warn.textContent = "";
    input.classList.remove("input-warn-field"); input.classList.add("input-valid");
  }
}

// Submit prediction
document.getElementById("predictForm").addEventListener("submit", async function(e) {
  e.preventDefault();

  // Show loading
  document.getElementById("resultEmpty").style.display = "none";
  document.getElementById("resultLoading").style.display = "block";
  document.getElementById("resultContent").style.display = "none";
  document.getElementById("resultPanel").style.display = "block";

  const data = {
    pregnancies:    parseFloat(document.getElementById("pregnancies").value),
    glucose:        parseFloat(document.getElementById("glucose").value),
    bloodpressure:  parseFloat(document.getElementById("bloodpressure").value),
    skinthickness:  parseFloat(document.getElementById("skinthickness").value),
    insulin:        parseFloat(document.getElementById("insulin").value),
    bmi:            parseFloat(document.getElementById("bmi").value),
    dpf:            parseFloat(document.getElementById("dpf").value),
    age:            parseFloat(document.getElementById("age").value),
  };

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    });
    const result = await response.json();

    document.getElementById("resultLoading").style.display = "none";
    document.getElementById("resultContent").style.display = "block";

    // Set result header
    const isDiabetic = result.result === "Diabetic";
    const cat = result.category;

    const catColors = { Low: "#27ae60", Moderate: "#f39c12", High: "#e74c3c" };
    const catIcons  = { Low: "✅", Moderate: "⚠️", High: "🔴" };

    document.getElementById("resultIcon").textContent = catIcons[cat] || "🩺";
    document.getElementById("resultTitle").textContent = result.result;
    document.getElementById("resultTitle").style.color = catColors[cat];
    document.getElementById("resultSubtitle").textContent = `${cat} Risk Level — Confidence: ${result.confidence}%`;

    // Animate circular arc
    const arc = document.getElementById("riskArc");
    const pct = result.risk_percent;
    const circumference = 2 * Math.PI * 50; // r=50
    const offset = circumference - (pct / 100) * circumference;
    arc.style.stroke = catColors[cat];
    arc.style.transition = "stroke-dashoffset 1.5s ease";
    setTimeout(() => { arc.setAttribute("stroke-dashoffset", offset); }, 100);
    document.getElementById("riskPct").textContent = pct + "%";
    document.getElementById("riskPct").style.color = catColors[cat];

    // Stats
    document.getElementById("resCat").textContent = cat;
    document.getElementById("resCat").style.color = catColors[cat];
    document.getElementById("resConf").textContent = result.confidence + "%";

    // Progress bar
    document.getElementById("progressBar").style.width = pct + "%";

    // Recommendations
    const recs = result.recommendations;
    const recList = document.getElementById("recList");
    recList.innerHTML = "";
    recs.general.forEach(tip => {
      const li = document.createElement("li"); li.textContent = tip; recList.appendChild(li);
    });

    const eatList = document.getElementById("eatList");
    eatList.innerHTML = "";
    recs.foods_eat.forEach(food => {
      const li = document.createElement("li"); li.textContent = food; eatList.appendChild(li);
    });

    const avoidList = document.getElementById("avoidList");
    avoidList.innerHTML = "";
    recs.foods_avoid.forEach(food => {
      const li = document.createElement("li"); li.textContent = food; avoidList.appendChild(li);
    });

    // Download link
    document.getElementById("downloadBtn").href = "/report/" + result.prediction_id;

  } catch (err) {
    document.getElementById("resultLoading").style.display = "none";
    document.getElementById("resultContent").style.display = "block";
    document.getElementById("resultTitle").textContent = "Error";
    document.getElementById("resultSubtitle").textContent = "Could not connect to prediction server. Make sure Flask is running.";
  }
});
