// 검토 의견은 이 브라우저에 기기·기간별로 저장한다.
(() => {
  const form = document.getElementById("evidence-review-form");
  if (!form || form.dataset.draftReady) return;
  form.dataset.draftReady = "true";
  const status = form.querySelector("[data-draft-status]");
  const fields = Array.from(form.querySelectorAll("input[type=text], textarea, select"));
  const scope = ["code", "group", "start", "end"].map(name => form.elements.namedItem(name).value);
  const key = "rds:evidence-review:v1:" + JSON.stringify(scope);

  function save() {
    const values = Object.fromEntries(fields.map(field => [field.name, field.value]));
    try {
      localStorage.setItem(key, JSON.stringify({version: 1, fields: values}));
      status.textContent = "이 브라우저에 저장했습니다. 새로고침해도 복원됩니다.";
    } catch {
      status.textContent = "이 브라우저에서 자동 저장을 사용할 수 없습니다. 부록을 내려받아 보관하세요.";
    }
  }

  try {
    const saved = localStorage.getItem(key);
    if (saved) {
      const draft = JSON.parse(saved);
      if (draft.version === 1 && draft.fields && typeof draft.fields === "object") {
        for (const field of fields) {
          const value = draft.fields[field.name];
          if (typeof value !== "string") continue;
          if (field.tagName === "SELECT") {
            if (Array.from(field.options).some(option => option.value === value)) field.value = value;
          } else {
            field.value = value.slice(0, field.maxLength);
          }
        }
        status.textContent = "이 기기·기간에 저장된 검토 의견을 복원했습니다.";
      }
    }
  } catch {
    status.textContent = "저장된 의견을 복원할 수 없습니다. 부록을 내려받아 보관하세요.";
  }

  form.addEventListener("input", save);
  form.addEventListener("change", save);
  form.addEventListener("submit", save);
  form.querySelector("[data-clear-draft]").addEventListener("click", () => {
    try {
      localStorage.removeItem(key);
      form.reset();
      status.textContent = "이 기기·기간에 저장된 의견을 지웠습니다.";
    } catch {
      status.textContent = "저장된 의견을 지울 수 없습니다. 브라우저 저장 설정을 확인하세요.";
    }
  });
})();
