// 검토 의견은 이 브라우저에 기기·기간별로 저장한다.
(() => {
  const form = document.getElementById("evidence-review-form");
  if (!form || form.dataset.draftReady) return;
  form.dataset.draftReady = "true";
  const status = form.querySelector("[data-draft-status]");
  const fields = Array.from(form.querySelectorAll("input[type=text], textarea, select"));
  const scope = ["code", "group", "start", "end"].map(name => form.elements.namedItem(name).value);
  const key = "rds:evidence-review:v1:" + JSON.stringify(scope);
  const transferKey = "rds:evidence-review:import:v1";
  const currentValues = () => Object.fromEntries(fields.map(field => [field.name, field.value]));

  function restore(values) {
    for (const field of fields) {
      const value = values[field.name];
      if (typeof value !== "string") continue;
      if (field.tagName === "SELECT") {
        if (Array.from(field.options).some(option => option.value === value)) field.value = value;
      } else {
        field.value = value.slice(0, field.maxLength);
      }
    }
  }

  function save() {
    try {
      localStorage.setItem(key, JSON.stringify({version: 1, fields: currentValues()}));
      status.textContent = "이 브라우저에 저장했습니다. 새로고침해도 복원됩니다.";
      return true;
    } catch {
      status.textContent = "이 브라우저에서 자동 저장을 사용할 수 없습니다. 부록을 내려받아 보관하세요.";
      return false;
    }
  }

  try {
    const saved = localStorage.getItem(key);
    if (saved) {
      const draft = JSON.parse(saved);
      if (draft.version === 1 && draft.fields && typeof draft.fields === "object") {
        restore(draft.fields);
        status.textContent = "이 기기·기간에 저장된 검토 의견을 복원했습니다.";
      }
    }
  } catch {
    status.textContent = "저장된 의견을 복원할 수 없습니다. 부록을 내려받아 보관하세요.";
  }

  function importFields(draft) {
    const existing = currentValues();
    const hasEdits = fields.some(field => existing[field.name] !==
      (field.tagName === "SELECT" ? field.options[0].value : field.defaultValue));
    const differs = fields.some(field => existing[field.name] !== draft.fields[field.name]);
    if (hasEdits && differs && !window.confirm("이 기기·기간의 기존 초안을 파일 내용으로 바꿀까요?")) {
      status.textContent = "초안 불러오기를 취소했습니다.";
      return;
    }
    restore(draft.fields);
    if (save()) status.textContent = "초안 파일을 불러와 이 브라우저에 저장했습니다.";
  }

  try {
    const pending = sessionStorage.getItem(transferKey);
    if (pending) {
      sessionStorage.removeItem(transferKey);
      const draft = JSON.parse(pending);
      if (JSON.stringify(draft.scope) === JSON.stringify(scope)) importFields(draft);
      else status.textContent = "파일의 기기나 기간을 현재 데이터에서 열 수 없습니다.";
    }
  } catch {
    // 브라우저가 저장소 접근을 차단해도 현재 범위의 파일은 직접 열 수 있다.
  }

  form.querySelector("[data-export-draft]").addEventListener("click", () => {
    const data = JSON.stringify({format: "rds-review-draft", version: 1, scope, fields: currentValues()});
    const url = URL.createObjectURL(new Blob([data], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = `review-draft_${scope[0]}_${scope[2]}-${scope[3]}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  const fileInput = form.querySelector("[data-import-draft]");
  form.querySelector("[data-open-draft]").addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];
    fileInput.value = "";
    if (!file) return;
    try {
      if (file.size > 256_000) throw new Error();
      const draft = JSON.parse(await file.text());
      if (draft?.format !== "rds-review-draft" || draft.version !== 1 ||
          !Array.isArray(draft.scope) || draft.scope.length !== 4 || !draft.fields) throw new Error();
      const [code, group, start, end] = draft.scope;
      if (!["NAY", "PHL"].includes(code) || typeof group !== "string" || group.length > 100 ||
          ![start, end].every(year => typeof year === "string" && /^\d{4}$/.test(year)) || start > end ||
          fields.some(field => {
            const value = draft.fields[field.name];
            return typeof value !== "string" || (field.tagName === "SELECT"
              ? !Array.from(field.options).some(option => option.value === value)
              : value.length > field.maxLength);
          })) throw new Error();
      if (JSON.stringify(draft.scope) === JSON.stringify(scope)) {
        importFields(draft);
        return;
      }
      sessionStorage.setItem(transferKey, JSON.stringify(draft));
      const url = new URL(location.href);
      url.search = new URLSearchParams({code, group, from: start, to: end});
      url.hash = "";
      location.assign(url);
    } catch {
      status.textContent = "초안 파일을 열 수 없습니다. 이 앱에서 받은 초안 파일을 선택하고 브라우저 저장 설정을 확인하세요.";
    }
  });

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
