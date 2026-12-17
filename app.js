(() => {
  "use strict";

  const STORAGE_KEY = "ai_resume_matcher_history_v1";
  const THEME_KEY = "ai_resume_matcher_theme_v1";

  const SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "sql", "mysql", "postgresql",
    "mongodb", "html", "css", "react", "angular", "node.js", "django", "flask", "fastapi",
    "machine learning", "deep learning", "artificial intelligence", "data science",
    "data analysis", "nlp", "natural language processing", "tensorflow", "pytorch", "pandas",
    "numpy", "scikit-learn", "matplotlib", "seaborn", "opencv", "jupyter notebook", "streamlit",
    "aws", "azure", "docker", "kubernetes", "git", "github", "linux", "ci/cd", "rest api",
    "excel", "power bi", "tableau", "communication", "leadership", "problem solving",
    "teamwork", "project management"
  ];

  const PRETTY_SKILLS = {
    sql: "SQL", nlp: "NLP", aws: "AWS", css: "CSS", html: "HTML", mysql: "MySQL",
    postgresql: "PostgreSQL", mongodb: "MongoDB", javascript: "JavaScript",
    typescript: "TypeScript", "node.js": "Node.js", fastapi: "FastAPI",
    tensorflow: "TensorFlow", pytorch: "PyTorch", numpy: "NumPy",
    "scikit-learn": "Scikit-learn", github: "GitHub", "power bi": "Power BI",
    opencv: "OpenCV", "ci/cd": "CI/CD", "rest api": "REST API"
  };

  const STOP_WORDS = new Set([
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he", "in",
    "is", "it", "its", "of", "on", "that", "the", "to", "was", "were", "will", "with",
    "or", "we", "you", "your", "our", "their", "this", "these", "those", "have", "had",
    "can", "could", "should", "would", "may", "might", "must", "not", "no", "but", "if",
    "into", "over", "under", "about", "above", "below", "all", "any", "both", "each",
    "more", "most", "other", "some", "such", "than", "too", "very"
  ]);

  const EDU_LEVELS = [
    [4, /(?:^|[^a-z])(ph\.?d|doctorate)(?![a-z])/i],
    [3, /(?:^|[^a-z])(m\.?tech|m\.?sc|m\.e\.|mca|mba|master'?s|master of|masters)(?![a-z])/i],
    [2, /(?:^|[^a-z])(b\.?tech|b\.?sc|b\.e\.|bca|bba|b\.?com|bachelor)(?![a-z])/i],
    [1, /(?:^|[^a-z])(diploma)(?![a-z])/i]
  ];
  const LEVEL_NAMES = { 0: "Not found", 1: "Diploma", 2: "Bachelor's", 3: "Master's", 4: "PhD" };

  const state = {
    resumeFile: null,
    resumeText: "",
    jdFile: null,
    jdFileText: "",
    analysis: null,
    history: loadHistory(),
    theme: localStorage.getItem(THEME_KEY) || "light"
  };

  // ---------------- Utilities ----------------
  function esc(val) {
    return String(val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function cleanText(text) {
    return text.replace(/\s+/g, " ").trim();
  }

  function maskContact(text) {
    return text
      .replace(/[\w.+-]+@[\w-]+\.[\w.-]+/g, "[EMAIL REDACTED]")
      .replace(/(^|[^\w])(\+?\d[\d\s().-]{7,}\d)(?!\w)/g, "$1[PHONE REDACTED]");
  }

  function prettySkill(skill) {
    if (PRETTY_SKILLS[skill]) return PRETTY_SKILLS[skill];
    return skill.replace(/\b\w/g, (ch) => ch.toUpperCase());
  }

  function joinAnd(items) {
    const formatted = items.map(prettySkill);
    if (formatted.length <= 1) return formatted.join("");
    return formatted.slice(0, -1).join(", ") + " and " + formatted[formatted.length - 1];
  }

  function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function skillMatches(text, skill) {
    const pattern = new RegExp("(^|[^a-z0-9+#.])" + escapeRegex(skill) + "(?![a-z0-9+#])", "gi");
    const matches = text.toLowerCase().match(pattern);
    return matches ? matches.length : 0;
  }

  function extractSkills(text) {
    return SKILLS.filter((s) => skillMatches(text, s) > 0).sort();
  }

  function sectionScore(text) {
    const low = text.toLowerCase();
    const sections = ["experience", "education", "skills", "projects", "summary", "certification"];
    const hits = sections.filter((s) => low.includes(s)).length;
    return Math.round((hits / sections.length) * 1000) / 10;
  }

  function resumeYears(text) {
    const matches = [...text.toLowerCase().matchAll(/(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)/g)];
    if (!matches.length) return 0;
    return Math.max(...matches.map((m) => parseFloat(m[1])));
  }

  function requiredYears(text) {
    const low = text.toLowerCase();
    const rangeRegex = /(\d+)\s*(?:-|–|to)\s*\d+\s*\+?\s*(?:years?|yrs?)/g;
    const vals = [...low.matchAll(rangeRegex)].map((m) => parseFloat(m[1]));
    const stripped = low.replace(rangeRegex, " ");
    for (const m of stripped.matchAll(/(\d+)\s*\+?\s*(?:years?|yrs?)/g)) {
      vals.push(parseFloat(m[1]));
    }
    return vals.length ? Math.max(...vals) : 0;
  }

  function eduLevels(text) {
    const found = [];
    for (const [lvl, regex] of EDU_LEVELS) {
      if (regex.test(text)) found.push(lvl);
    }
    return found;
  }

  function educationText(text) {
    const m = text.match(
      /(?:^|[^a-z])(b\.?\s?tech|b\.?\s?sc|bca|bba|b\.?com|bachelor[^\n,;|]{0,40}|m\.?\s?tech|m\.?\s?sc|mca|mba|master[^\n,;|]{0,40}|ph\.?d)[^\n,;|]{0,45}/i
    );
    return m ? cleanText(m[0]).slice(0, 60) : "Not found";
  }

  function guessName(text) {
    const lines = text.split(/\r?\n/).slice(0, 8);
    for (const line of lines) {
      const cleaned = line.trim();
      const words = cleaned.split(/\s+/).filter(Boolean);
      if (
        words.length >= 2 &&
        words.length <= 4 &&
        /^[A-Za-z][A-Za-z .'-]+$/.test(cleaned) &&
        !/resume|curriculum|vitae|profile|summary|objective/i.test(cleaned)
      ) {
        return cleaned === cleaned.toUpperCase()
          ? cleaned.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase())
          : cleaned;
      }
    }
    return "Not found";
  }

  function guessPhone(text) {
    const matches = text.matchAll(/(?:^|[^\w])(\+?\d[\d\s().-]{8,}\d)(?!\w)/g);
    for (const m of matches) {
      const digits = m[1].replace(/\D/g, "");
      if (digits.length >= 9 && digits.length <= 13) {
        return cleanText(m[1]);
      }
    }
    return "Not found";
  }

  function guessEmail(text) {
    const m = text.match(/[\w.+-]+@[\w-]+\.[\w.-]+/);
    return m ? m[0] : "Not found";
  }

  function guessLocation(text) {
    const head = text.slice(0, 700);
    const labeled = head.match(/(?:location|address|city)\s*[:\-]\s*([^\n|]{3,60})/i);
    if (labeled) return labeled[1].trim();
    const cityCountry = head.match(/\b([A-Z][a-z]+(?: [A-Z][a-z]+)?),\s*([A-Z][a-z]+(?: [A-Z][a-z]+)?|[A-Z]{2})\b/);
    return cityCountry ? cityCountry[0] : "Not found";
  }

  // ---------------- Trained Corpus TF-IDF + Cosine Similarity ----------------
  function tokenize(text) {
    const words = text
      .toLowerCase()
      .replace(/[^a-z0-9+#.\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length > 1 && !STOP_WORDS.has(w));
    const ngrams = [...words];
    for (let i = 0; i < words.length - 1; i++) {
      ngrams.push(words[i] + " " + words[i + 1]);
    }
    return ngrams;
  }

  function computeTfidfSimilarity(textA, textB) {
    const tokensA = tokenize(textA);
    const tokensB = tokenize(textB);
    if (!tokensA.length || !tokensB.length) return 0;

    const tfMaps = [tokensA, tokensB].map((tokens) => {
      const counts = new Map();
      for (const t of tokens) counts.set(t, (counts.get(t) || 0) + 1);
      return counts;
    });

    const trained = window.TRAINED_ATS_MODEL;
    const vocab = trained && trained.idf
      ? new Set([...tokensA, ...tokensB].filter((t) => Object.prototype.hasOwnProperty.call(trained.idf, t)))
      : new Set([...tokensA, ...tokensB]);

    if (!vocab.size) {
      // Fallback to pairwise terms if none overlap the trained vocabulary
      for (const t of [...tokensA, ...tokensB]) vocab.add(t);
    }

    const vecA = [];
    const vecB = [];
    for (const term of vocab) {
      const tfA = tfMaps[0].get(term) || 0;
      const tfB = tfMaps[1].get(term) || 0;
      let idf;
      if (trained && trained.idf && Object.prototype.hasOwnProperty.call(trained.idf, term)) {
        idf = trained.idf[term];
      } else {
        const df = (tfA > 0 ? 1 : 0) + (tfB > 0 ? 1 : 0);
        idf = Math.log((1 + 2) / (1 + df)) + 1;
      }
      const wA = tfA > 0 ? (1 + Math.log(tfA)) * idf : 0;
      const wB = tfB > 0 ? (1 + Math.log(tfB)) * idf : 0;
      vecA.push(wA);
      vecB.push(wB);
    }

    let dot = 0;
    let normA = 0;
    let normB = 0;
    for (let i = 0; i < vecA.length; i++) {
      dot += vecA[i] * vecB[i];
      normA += vecA[i] * vecA[i];
      normB += vecB[i] * vecB[i];
    }
    if (!normA || !normB) return 0;
    const sim = (dot / (Math.sqrt(normA) * Math.sqrt(normB))) * 100;
    return Math.max(0, Math.min(100, sim));
  }

  function categorize(score) {
    if (score >= 70) return { status: "Strong Match", colorVar: "var(--green)", softVar: "var(--sg)" };
    if (score >= 40) return { status: "Moderate Match", colorVar: "var(--yellow)", softVar: "var(--sy)" };
    return { status: "Weak Match", colorVar: "var(--red)", softVar: "var(--sr)" };
  }

  function analyzeResume(resumeText, jobDescription) {
    const semantic = computeTfidfSimilarity(resumeText, jobDescription);
    const resumeSkills = extractSkills(resumeText);
    const jobSkills = extractSkills(jobDescription);
    const resumeSet = new Set(resumeSkills);
    const jobSet = new Set(jobSkills);

    const matched = jobSkills.filter((s) => resumeSet.has(s));
    const missing = jobSkills.filter((s) => !resumeSet.has(s));
    const extra = resumeSkills.filter((s) => !jobSet.has(s));
    const keywordScore = jobSkills.length ? (matched.length / jobSkills.length) * 100 : Math.min(100, semantic);

    const haveYears = resumeYears(resumeText);
    const needYears = requiredYears(jobDescription);
    let expScore;
    if (needYears > 0) {
      expScore = Math.min(100, (haveYears / needYears) * 100);
    } else {
      expScore = haveYears > 0 ? 100 : semantic;
    }

    const haveLvls = eduLevels(resumeText);
    const needLvls = eduLevels(jobDescription);
    const haveLvl = haveLvls.length ? Math.max(...haveLvls) : 0;
    const needLvl = needLvls.length ? Math.min(...needLvls) : 0;
    let eduScore;
    if (needLvl > 0) {
      eduScore = Math.min(100, (haveLvl / needLvl) * 100);
    } else {
      eduScore = haveLvl > 0 ? 100 : 50;
    }

    const formatting = sectionScore(resumeText);
    const trained = window.TRAINED_ATS_MODEL;
    let rawScore;
    if (trained && Array.isArray(trained.weights) && trained.weights.length === 5) {
      const feats = [semantic, keywordScore, expScore, eduScore, formatting];
      rawScore = trained.intercept + feats.reduce((sum, v, idx) => sum + v * trained.weights[idx], 0);
    } else {
      rawScore = semantic * 0.35 + keywordScore * 0.35 + expScore * 0.15 + eduScore * 0.1 + formatting * 0.05;
    }
    const atsScore = Math.round(Math.max(0, Math.min(100, rawScore)) * 10) / 10;

    const cat = categorize(atsScore);
    const pool = (matched.length ? matched : jobSkills)
      .slice()
      .sort((a, b) => skillMatches(jobDescription, b) - skillMatches(jobDescription, a))
      .slice(0, 5);

    const levels = pool.map((skill) => {
      const youC = skillMatches(resumeText, skill);
      const reqC = skillMatches(jobDescription, skill);
      return {
        skill,
        you: youC ? Math.min(100, 55 + 15 * youC) : 0,
        req: Math.min(100, 55 + 15 * reqC)
      };
    });

    return {
      semantic,
      atsScore,
      status: cat.status,
      colorVar: cat.colorVar,
      softVar: cat.softVar,
      matched,
      missing,
      extra,
      resumeSkills,
      jobSkills,
      keywordScore,
      expScore,
      eduScore,
      formatting,
      levels,
      haveYears,
      needYears,
      haveLvl,
      needLvl,
      info: {
        name: guessName(resumeText),
        email: guessEmail(resumeText),
        phone: guessPhone(resumeText),
        education: educationText(resumeText),
        location: guessLocation(resumeText)
      }
    };
  }

  // ---------------- File Readers (PDF / DOCX / TXT) ----------------
  async function extractFileText(file) {
    if (!file) return "";
    const lower = file.name.toLowerCase();
    if (lower.endsWith(".txt")) {
      return await file.text();
    }
    if (lower.endsWith(".pdf")) {
      if (!window.pdfjsLib) {
        throw new Error("PDF.js library failed to load. Check your internet connection or upload a .txt/.docx file.");
      }
      window.pdfjsLib.GlobalWorkerOptions.workerSrc =
        "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
      const arrayBuffer = await file.arrayBuffer();
      const pdf = await window.pdfjsLib.getDocument({ data: arrayBuffer }).promise;
      const pages = [];
      for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const content = await page.getTextContent();
        pages.push(content.items.map((item) => item.str).join(" "));
      }
      return pages.join("\n");
    }
    if (lower.endsWith(".docx")) {
      if (!window.mammoth) {
        throw new Error("Mammoth.js library failed to load. Check your internet connection or upload a .txt/.pdf file.");
      }
      const arrayBuffer = await file.arrayBuffer();
      const result = await window.mammoth.extractRawText({ arrayBuffer });
      return result.value || "";
    }
    throw new Error("Unsupported file type. Please upload PDF, DOCX, or TXT.");
  }

  // ---------------- Persistence ----------------
  function loadHistory() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  function saveHistory() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.history));
    } catch {
      // Ignore storage quota errors
    }
  }

  // ---------------- Rendering ----------------
  function showAlert(msg, type = "warn") {
    const el = document.getElementById("analyzerAlert");
    el.textContent = msg;
    el.className = `alert ${type}`;
    el.classList.remove("hidden");
  }

  function hideAlert() {
    document.getElementById("analyzerAlert").classList.add("hidden");
  }

  function chipsHtml(items, kind) {
    if (!items.length) return '<span class="small-note">None</span>';
    return '<div class="chips">' + items.map((s) => `<span class="chip chip-${kind}">${esc(prettySkill(s))}</span>`).join("") + "</div>";
  }

  function renderResults(r) {
    const container = document.getElementById("resultsContainer");
    const msgMap = {
      "Strong Match": "Excellent! Your resume matches well with the job description.",
      "Moderate Match": "Good start. Your resume partially matches the job description.",
      "Weak Match": "Your resume needs work to match this job description."
    };

    const deg = r.atsScore * 3.6;
    const orderedSkills = [...r.matched, ...r.resumeSkills.filter((s) => !r.matched.includes(s))].slice(0, 12);
    const expTxt = r.haveYears ? `${r.haveYears} Years` : "Not specified";

    const infoRows = [
      ["👤", "Name", r.info.name],
      ["✉️", "Email", r.info.email],
      ["📱", "Mobile", r.info.phone],
      ["💼", "Experience", expTxt],
      ["🎓", "Education", r.info.education],
      ["📍", "Location", r.info.location]
    ]
      .map(
        ([ic, k, v]) =>
          `<div class="info-row"><span>${ic}</span><span class="k">${k}</span><span class="v">${esc(v)}</span></div>`
      )
      .join("");

    let chartHtml;
    if (!r.levels.length) {
      chartHtml = '<div class="small-note" style="padding:30px 0">No recognised skills were found in the job description.</div>';
    } else {
      const grid = [0, 20, 40, 60, 80, 100]
        .map((p) => `<div class="bd-grid" style="bottom:${p}%"><span>${p}%</span></div>`)
        .join("");
      const groups = r.levels
        .map(
          (item) => `
          <div class="bd-group">
            <div class="bd-bar" style="height:${item.you}%;background:var(--primary)"><span>${item.you}%</span></div>
            <div class="bd-bar" style="height:${item.req}%;background:var(--purple)"><span>${item.req}%</span></div>
            <div class="bd-name">${esc(prettySkill(item.skill))}</div>
          </div>`
        )
        .join("");
      chartHtml = `<div class="bd-wrap">${grid}<div class="bd-bars">${groups}</div></div>`;
    }

    const totalSkills = r.jobSkills.length;
    let sumText = `Your resume demonstrates a ${r.status.toLowerCase()} with the job description. `;
    sumText += totalSkills
      ? `You have ${r.matched.length} of ${totalSkills} required skills`
      : "No recognised skills were found in the job description";
    sumText += r.missing.length
      ? `, but consider adding ${joinAnd(r.missing.slice(0, 3))} to improve your chances further.`
      : ", with no obvious skill gaps.";

    const recs = [];
    if (r.missing.length) {
      recs.push(`Add ${joinAnd(r.missing.slice(0, 4))} to your skills section — only if you genuinely have experience with them.`);
    }
    recs.push("Highlight your project experience with real-world examples and measurable results.");
    recs.push("Keep your resume concise and focused on relevant skills.");
    if (r.formatting < 60) {
      recs.push("Use clear section headings (Summary, Skills, Experience, Education, Projects).");
    }

    const haveExp = r.haveYears ? `${r.haveYears} years` : "Not specified in resume";
    const needExp = r.needYears ? `${r.needYears} years` : "Not specified in job description";
    const reqEdu = r.needLvl ? LEVEL_NAMES[r.needLvl] : "Not specified in job description";

    container.innerHTML = `
      <div class="results-grid">
        <div class="panel">
          <div class="res-title">📊 Analysis Results</div>
          <div class="res-hero">
            <div class="donut" style="background:conic-gradient(${r.colorVar} ${deg}deg, var(--track) 0)">
              <div class="donut-in">
                <div class="donut-num">${Math.round(r.atsScore)}<span>/100</span></div>
                <div class="donut-lbl">ATS Score</div>
              </div>
            </div>
            <div class="hero-body">
              <span class="cat-pill" style="background:${r.softVar};color:${r.colorVar}">🏆 ${r.status}</span>
              <div class="hero-msg">${msgMap[r.status]}</div>
              <div class="mini-stats">
                <div class="mini"><div class="mini-v">${Math.round(r.keywordScore)}%</div><div class="mini-l">Skills Match</div></div>
                <div class="mini"><div class="mini-v">${Math.round(r.expScore)}%</div><div class="mini-l">Experience Match</div></div>
                <div class="mini"><div class="mini-v">${Math.round(r.eduScore)}%</div><div class="mini-l">Education Match</div></div>
              </div>
            </div>
          </div>

          <div class="cat-row">
            <span class="cat-title">Match Category</span>
            <span class="cat-pill sm" style="background:${r.softVar};color:${r.colorVar}">${r.status}</span>
          </div>
          <div class="legend">
            <span><i style="background:var(--green)"></i>Strong Match <small>(70–100%)</small></span>
            <span><i style="background:var(--yellow)"></i>Moderate Match <small>(40–69%)</small></span>
            <span><i style="background:var(--red)"></i>Weak Match <small>(0–39%)</small></span>
          </div>

          <div class="sub-grid">
            <div>
              <div class="sub-card">
                <div class="sub-head"><span>🧩 Key Skills Found</span><span class="sub-pill">Top Skills</span></div>
                ${chipsHtml(orderedSkills, "green")}
              </div>
              <div class="sub-card">
                <div class="sub-head"><span>🪪 Candidate Information</span><span class="sub-pill">Extracted</span></div>
                ${infoRows}
              </div>
            </div>

            <div class="sub-card">
              <div class="sub-head"><span>📊 Skills Match Breakdown</span></div>
              <div class="bd-legend">
                <span><i style="background:var(--primary)"></i>Your Skills</span>
                <span><i style="background:var(--purple)"></i>Required Skills</span>
              </div>
              ${chartHtml}
              <div class="small-note">Bars show how prominently each skill appears (mentions) in the resume vs. the job description.</div>
              <div class="meter">
                <div class="meter-h"><span>🎯 Experience Match</span><b>${Math.round(r.expScore)}%</b></div>
                <div class="track"><div class="fill" style="width:${Math.min(r.expScore, 100)}%;background:var(--green)"></div></div>
              </div>
              <div class="meter">
                <div class="meter-h"><span>🎓 Education Match</span><b>${Math.round(r.eduScore)}%</b></div>
                <div class="track"><div class="fill" style="width:${Math.min(r.eduScore, 100)}%;background:var(--primary)"></div></div>
              </div>
            </div>
          </div>
        </div>

        <div>
          <div class="panel">
            <div class="res-title">📈 Detailed Analysis</div>
            <div class="tab-bar">
              <button class="tab-btn active" data-tab="skills">Skills Analysis</button>
              <button class="tab-btn" data-tab="experience">Experience Analysis</button>
              <button class="tab-btn" data-tab="education">Education Analysis</button>
            </div>
            <div class="tab-panel active" id="tab-skills">
              <div class="da-row">
                <div class="da-ic" style="background:var(--green)">✓</div>
                <div class="da-t">Matched Skills</div>
                <div class="da-c" style="color:var(--green)">${r.matched.length}/${totalSkills}</div>
              </div>
              ${chipsHtml(r.matched, "green")}
              <div class="da-row">
                <div class="da-ic" style="background:var(--red)">✕</div>
                <div class="da-t">Missing Skills</div>
                <div class="da-c" style="color:var(--red)">${r.missing.length}/${totalSkills}</div>
              </div>
              ${chipsHtml(r.missing, "red")}
              <div class="da-row">
                <div class="da-ic" style="background:var(--primary)">+</div>
                <div class="da-t">Additional Skills <small>(Found in Resume)</small></div>
                <div class="da-c">${r.extra.length}</div>
              </div>
              ${chipsHtml(r.extra.slice(0, 12), "blue")}
            </div>
            <div class="tab-panel" id="tab-experience">
              <div class="insight">💼 Resume experience: <b>${esc(haveExp)}</b></div>
              <div class="insight">📋 Required experience: <b>${esc(needExp)}</b></div>
              <div class="insight">🎯 Experience match: <b>${Math.round(r.expScore)}%</b></div>
            </div>
            <div class="tab-panel" id="tab-education">
              <div class="insight">🎓 Resume education: <b>${esc(r.info.education)}</b></div>
              <div class="insight">📋 Required level: <b>${esc(reqEdu)}</b></div>
              <div class="insight">🎯 Education match: <b>${Math.round(r.eduScore)}%</b></div>
            </div>
          </div>

          <div class="panel">
            <div class="sum-title"><span style="font-size:22px">💡</span>Summary</div>
            <div class="sum-text">${esc(sumText)}</div>
            <div class="rec-box">
              <div class="rec-title">🎯 Recommendation</div>
              ${recs.map((rec) => `<div class="rec-item"><b>✓</b><span>${esc(rec)}</span></div>`).join("")}
            </div>
          </div>
        </div>
      </div>
      <button class="btn-secondary" id="clearResultBtn">🗑️ Clear Current Result</button>
    `;

    container.classList.remove("hidden");

    container.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        container.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        container.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        container.querySelector(`#tab-${btn.dataset.tab}`).classList.add("active");
      });
    });

    document.getElementById("clearResultBtn").addEventListener("click", () => {
      state.analysis = null;
      container.classList.add("hidden");
      container.innerHTML = "";
      hideAlert();
    });
  }

  function renderDashboard() {
    const h = state.history;
    const total = h.length;
    const avg = total ? h.reduce((acc, x) => acc + x.score, 0) / total : 0;
    const strong = h.filter((x) => x.score >= 70).length;
    const moderate = h.filter((x) => x.score >= 40 && x.score < 70).length;
    const weak = h.filter((x) => x.score < 40).length;
    const latest = total ? h[total - 1] : null;

    const stats = [
      ["📄", "Total Resumes", total, "Analyzed"],
      ["🎯", "Average ATS", avg.toFixed(1), "Out of 100"],
      ["🏆", "Strong Matches", strong, "70–100"],
      ["📈", "Moderate Matches", moderate, "40–69"],
      ["⚠️", "Weak Matches", weak, "Below 40"]
    ];

    document.getElementById("dashboardStats").innerHTML = stats
      .map(
        ([ic, lbl, val, note]) => `
        <div class="stat-card">
          <div class="stat-icon">${ic}</div>
          <div class="stat-label">${lbl}</div>
          <div class="stat-value">${val}</div>
          <div class="small-note">${note}</div>
        </div>`
      )
      .join("");

    const latestCard = document.getElementById("latestAnalysisCard");
    if (latest) {
      const cat = categorize(latest.score);
      latestCard.innerHTML = `
        <div class="card-title">🕘 Latest Analysis</div>
        <div style="font-size:27px;font-weight:850;margin:6px 0 8px;">${Math.round(latest.score)}/100</div>
        <span class="cat-pill sm" style="background:${cat.softVar};color:${cat.colorVar}">${esc(latest.status)}</span>
      `;
    } else {
      latestCard.innerHTML = `
        <div class="card-title">🕘 Latest Analysis</div>
        <div class="small-note">No analysis yet. Start with Resume Analyzer.</div>
      `;
    }

    const chartsEl = document.getElementById("dashboardCharts");
    if (!total) {
      chartsEl.innerHTML = `
        <div class="card" style="text-align:center;padding:45px">
          <div style="font-size:42px">📊</div>
          <h3>No analytics yet</h3>
          <div class="small-note">Analyze your first resume to populate the dashboard charts.</div>
        </div>`;
      return;
    }

    // Inline SVG trend line + category bar chart
    const w = 480;
    const hPx = 190;
    const pad = 28;
    const points = h
      .map((item, idx) => {
        const x = total === 1 ? w / 2 : pad + (idx / (total - 1)) * (w - pad * 2);
        const y = hPx - pad - (item.score / 100) * (hPx - pad * 2);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");

    const maxCount = Math.max(strong, moderate, weak, 1);
    const barRows = [
      ["Strong", strong, "var(--green)"],
      ["Moderate", moderate, "var(--yellow)"],
      ["Weak", weak, "var(--red)"]
    ]
      .map(([lbl, count, color]) => {
        const pct = Math.round((count / maxCount) * 100);
        return `
          <div class="meter">
            <div class="meter-h"><span>${lbl}</span><b>${count}</b></div>
            <div class="track"><div class="fill" style="width:${pct}%;background:${color}"></div></div>
          </div>`;
      })
      .join("");

    const recentRows = h
      .slice(-8)
      .reverse()
      .map(
        (x) => `
        <tr>
          <td>${esc(x.filename)}</td>
          <td>${Math.round(x.score)}/100</td>
          <td>${esc(x.status)}</td>
          <td>${esc(x.date)}</td>
        </tr>`
      )
      .join("");

    chartsEl.innerHTML = `
      <div class="dash-charts">
        <div class="card">
          <div class="card-title">📈 ATS Score Trend</div>
          <svg viewBox="0 0 ${w} ${hPx}" style="width:100%;height:200px">
            <line x1="${pad}" y1="${pad}" x2="${pad}" y2="${hPx - pad}" stroke="var(--border)" />
            <line x1="${pad}" y1="${hPx - pad}" x2="${w - pad}" y2="${hPx - pad}" stroke="var(--border)" />
            <polyline fill="none" stroke="var(--primary)" stroke-width="3" points="${points}" />
          </svg>
        </div>
        <div class="card">
          <div class="card-title">📊 Match Category Distribution</div>
          ${barRows}
        </div>
      </div>
      <div class="card">
        <div class="card-title">Recent Analyses</div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Resume</th><th>ATS Score</th><th>Status</th><th>Date</th></tr></thead>
            <tbody>${recentRows}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  function renderHistory() {
    const el = document.getElementById("historyContent");
    if (!state.history.length) {
      el.innerHTML = '<div class="small-note" style="font-size:14px">No previous analyses found.</div>';
      return;
    }
    const rows = state.history
      .map(
        (x) => `
        <tr>
          <td>${esc(x.filename)}</td>
          <td>${x.score.toFixed(1)}</td>
          <td>${x.semantic.toFixed(1)}%</td>
          <td>${esc(x.status)}</td>
          <td>${esc(x.date)}</td>
        </tr>`
      )
      .join("");

    el.innerHTML = `
      <div class="table-wrap">
        <table>
          <thead><tr><th>Resume</th><th>ATS Score</th><th>Semantic %</th><th>Status</th><th>Date</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <div style="margin-top:14px">
        <button class="btn-secondary" id="clearHistoryBtn">🗑️ Clear Analysis History</button>
      </div>
    `;
    document.getElementById("clearHistoryBtn").addEventListener("click", () => {
      state.history = [];
      saveHistory();
      renderHistory();
      renderDashboard();
    });
  }

  // ---------------- Navigation & Event Wiring ----------------
  function switchPage(pageName) {
    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.page === pageName);
    });
    document.querySelectorAll(".page-view").forEach((sec) => {
      sec.classList.toggle("active", sec.id === `page-${pageName}`);
    });
    if (pageName === "Dashboard") renderDashboard();
    if (pageName === "History") renderHistory();
    document.getElementById("sidebar").classList.remove("open");
  }

  function applyTheme(theme) {
    state.theme = theme;
    document.body.setAttribute("data-theme", theme);
    document.getElementById("themeToggle").textContent = theme === "light" ? "☀️" : "🌙";
    localStorage.setItem(THEME_KEY, theme);
  }

  async function handleFileSelect(file, target) {
    if (!file) return;
    hideAlert();
    try {
      const text = await extractFileText(file);
      if (target === "resume") {
        state.resumeFile = file;
        state.resumeText = text;
        const pill = document.getElementById("resumeFilePill");
        pill.innerHTML = `<span>📄 ${esc(file.name)}</span><button class="file-clear" id="clearResumeBtn">✕</button>`;
        pill.classList.remove("hidden");
        document.getElementById("clearResumeBtn").addEventListener("click", () => {
          state.resumeFile = null;
          state.resumeText = "";
          document.getElementById("resumeInput").value = "";
          pill.classList.add("hidden");
          document.getElementById("previewExpander").classList.add("hidden");
        });
        if (text.trim()) {
          document.getElementById("resumePreview").textContent = maskContact(text).slice(0, 8000);
          document.getElementById("previewExpander").classList.remove("hidden");
        }
      } else {
        state.jdFile = file;
        state.jdFileText = text;
        const pill = document.getElementById("jdFilePill");
        pill.innerHTML = `<span>📋 ${esc(file.name)}</span><button class="file-clear" id="clearJdBtn">✕</button>`;
        pill.classList.remove("hidden");
        document.getElementById("clearJdBtn").addEventListener("click", () => {
          state.jdFile = null;
          state.jdFileText = "";
          document.getElementById("jdInput").value = "";
          pill.classList.add("hidden");
        });
      }
    } catch (err) {
      showAlert(`Unable to read file: ${err.message}`, "error");
    }
  }

  function wireDropzone(dropzoneEl, inputEl, target) {
    inputEl.addEventListener("change", (e) => {
      if (e.target.files[0]) handleFileSelect(e.target.files[0], target);
    });
    dropzoneEl.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzoneEl.classList.add("dragover");
    });
    dropzoneEl.addEventListener("dragleave", () => dropzoneEl.classList.remove("dragover"));
    dropzoneEl.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzoneEl.classList.remove("dragover");
      if (e.dataTransfer.files[0]) handleFileSelect(e.dataTransfer.files[0], target);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    applyTheme(state.theme);

    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchPage(btn.dataset.page));
    });

    document.getElementById("themeToggle").addEventListener("click", () => {
      applyTheme(state.theme === "light" ? "dark" : "light");
    });

    document.getElementById("mobileMenuBtn").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });

    document.getElementById("openAnalyzerBtn").addEventListener("click", () => switchPage("Analyzer"));

    wireDropzone(document.getElementById("resumeDropzone"), document.getElementById("resumeInput"), "resume");
    wireDropzone(document.getElementById("jdDropzone"), document.getElementById("jdInput"), "jd");

    document.getElementById("analyzeBtn").addEventListener("click", () => {
      hideAlert();
      const pastedJd = document.getElementById("jdTextarea").value || "";
      const jobText = state.jdFile ? state.jdFileText : pastedJd;

      if (!state.resumeFile) {
        showAlert("Please upload your resume first.", "warn");
        return;
      }
      if (!jobText.trim()) {
        showAlert("Please upload or paste a job description.", "warn");
        return;
      }
      if (!state.resumeText.trim()) {
        showAlert("Could not extract readable text from your resume.", "error");
        return;
      }

      const result = analyzeResume(state.resumeText, jobText);
      const nowStr = new Date().toLocaleString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
      });
      result.filename = state.resumeFile.name;
      result.date = nowStr;

      state.analysis = result;
      state.history.push({
        filename: state.resumeFile.name,
        score: result.atsScore,
        semantic: result.semantic,
        status: result.status,
        date: nowStr
      });
      saveHistory();
      showAlert("🎉 Analysis completed successfully!", "success");
      renderResults(result);
    });

    renderDashboard();
    renderHistory();
  });
})();
