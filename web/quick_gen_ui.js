/* AGY-Tavern One-Sentence AI IP Scenario & Character Card Generator UI */
(function () {
  "use strict";

  var _QG_BUSY = false;

  var SCENARIO_CHIPS = [
    { label: "⚔️ 咒术回战·涉谷事变", text: "咒术回战·涉谷事变：作为一名特级咒术师潜入万圣夜涉谷，尝试改写五条悟被封印与众人的命运" },
    { label: "🚂 星穹铁道·匹诺康尼", text: "崩坏：星穹铁道·匹诺康尼：作为星穹列车开拓者踏入白日梦酒店，卷入钟表匠遗产与谐乐大典迷局" },
    { label: "🪄 霍格沃茨四年级", text: "哈利·波特·霍格沃茨四年级：作为一名转学生参加三强争霸赛，结识熟悉的角色并暗中阻止伏地魔复活" },
    { label: "🗡️ 鬼灭之刃·无限城", text: "鬼灭之刃·无限城决战：作为鬼杀队新晋柱与众人坠入无限城，在绝境中逆转命运" },
    { label: "🌸 蔚蓝档案·基沃托斯", text: "蔚蓝档案·基沃托斯：作为夏莱老师处理各学园突发委托，日常吐槽与热血危机交织" },
  ];

  var CHARACTER_CHIPS = [
    { label: "🧝 葬送的芙莉莲·芙莉莲", text: "葬送的芙莉莲·芙莉莲：活了千年的精灵魔法使，嗜睡爱收集奇怪民间魔法、表面淡然实则温柔念旧" },
    { label: "💧 原神·芙宁娜", text: "原神·芙宁娜：退下水神舞台后的枫丹大明星，爱吃通心粉和小蛋糕、嘴硬爱演戏但内心细腻怕孤单" },
    { label: "🔥 崩铁·流萤", text: "崩坏：星穹铁道·流萤：萨姆装甲下的温柔少女，渴望像普通女孩一样感受烟火与短暂而炽热的时光" },
    { label: "🗡️ 明日方舟·拉普兰德", text: "明日方舟·拉普兰德：叙拉古出身的狂放鲁珀族剑客，戏谑挑衅却极度敏锐清醒" },
    { label: "☕ 毒舌青梅竹马学姐", text: "原创角色·毒舌傲娇的青梅竹马学姐：嘴上总是嫌弃你丢三落四，却在雨夜悄悄在楼下等你一起回家" },
  ];

  function _esc(s) {
    if (typeof esc === "function") return esc(String(s == null ? "" : s));
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function _escJs(s) {
    if (typeof escJs === "function") return escJs(String(s == null ? "" : s));
    return String(s == null ? "" : s).replace(/\\/g, "\\\\").replace(/'/g, "\\'");
  }

  function renderQuickGenBannerHtml(kind) {
    var isChar = kind === "character";
    var inputId = isChar ? "qgCharInput" : "qgScenInput";
    var statusId = isChar ? "qgCharStatus" : "qgScenStatus";
    var chips = isChar ? CHARACTER_CHIPS : SCENARIO_CHIPS;
    var title = isChar ? "✨ 一句话让 AI 帮你生成知名角色卡" : "✨ 一句话让 AI 帮你生成知名 IP 剧本";
    var sub = isChar
      ? "输入动漫、游戏、小说角色或原创人设，自动生成完整性格、口癖台词与多条不同情境开场白，可生成后直接开局。"
      : "输入想玩的动漫、游戏、小说世界或原创脑洞，自动搭建分幕主线、世界观与主角人设，可生成后立刻进戏。";
    var placeholder = isChar
      ? "例：葬送的芙莉莲·芙莉莲 / 原神·芙宁娜 / 温柔但有点腹黑的剑道部学姐…"
      : "例：咒术回战·涉谷事变 / 星穹铁道·匹诺康尼 / 霍格沃茨四年级 / 末世便利店求生…";
    var genBtnLabel = isChar ? "✨ AI 生成角色卡" : "✨ AI 生成剧本";
    var chipsHtml = chips.map(function (c) {
      return '<button type="button" class="qr-pill" onclick="window.QuickGenUI.fillIdea(\'' +
        inputId + '\', \'' + _escJs(c.text) + '\')">' + _esc(c.label) + "</button>";
    }).join("");

    return (
      '<div class="panel-box qg-banner" style="margin-bottom:14px;border-color:rgba(155,135,245,0.45);background:linear-gradient(135deg,rgba(155,135,245,0.12),rgba(234,185,109,0.07));">' +
      '  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">' +
      '    <div><strong style="font-size:13.5px;color:var(--text);">' + title + "</strong>" +
      '      <div style="font-size:11.5px;color:var(--text-muted);margin-top:2px;">' + sub + "</div>" +
      "    </div>" +
      '    <button type="button" class="btn sm" title="打开 AI 管家多轮细聊定制（适合要顺手搜立绘/改细节）" onclick="window.QuickGenUI.handOffToCopilot(\'' + kind + '\')">🤖 交给管家细聊</button>' +
      "  </div>" +
      '  <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">' +
      '    <input id="' + inputId + '" type="text" style="flex:1 1 260px;min-width:0;" placeholder="' + _esc(placeholder) + '" onkeydown="if(event.key===\'Enter\'){event.preventDefault();window.QuickGenUI.run(\'' + kind + '\',true);}" />' +
      '    <div style="display:flex;gap:6px;flex-wrap:wrap;flex-shrink:0;">' +
      '      <button type="button" class="btn sm" onclick="window.QuickGenUI.run(\'' + kind + '\', false)">' + genBtnLabel + "</button>" +
      '      <button type="button" class="btn sm primary" onclick="window.QuickGenUI.run(\'' + kind + '\', true)">🚀 生成并直接开局</button>' +
      "    </div>" +
      "  </div>" +
      '  <div class="qr-bar" style="margin-top:8px;margin-bottom:0;">' + chipsHtml + "</div>" +
      '  <div id="' + statusId + '" style="display:none;margin-top:8px;font-size:12px;color:var(--text-em);"></div>' +
      "</div>"
    );
  }

  function fillIdea(inputId, text) {
    var el = document.getElementById(inputId);
    if (!el) return;
    el.value = text;
    el.focus();
  }

  function handOffToCopilot(kind) {
    var inputId = kind === "character" ? "qgCharInput" : "qgScenInput";
    var idea = (document.getElementById(inputId)?.value || "").trim();
    var msg = idea
      ? (kind === "character"
          ? "帮我创建一张高质量角色卡并配好合适的设定与多条开场白：「" + idea + "」"
          : "帮我根据这个想法创建一套完整可玩的主线剧本（含分幕、世界书与主角人设）：「" + idea + "」")
      : (kind === "character"
          ? "我想让你帮我做一张知名动漫/游戏角色卡，你先问我想做哪位角色吧！"
          : "我想让你帮我做一套知名 IP 互动剧本，你先问我想玩哪部作品吧！");

    if (typeof isApiMode === "function" && isApiMode() && typeof toggleCopilotDrawer === "function" && typeof sendCopilotQuick === "function") {
      toggleCopilotDrawer(true);
      sendCopilotQuick(msg);
      return;
    }
    if (typeof _copyText === "function") {
      _copyText(msg).then(function () {
        if (typeof toast === "function") toast("📋 已复制定制指令，去反重力对话窗口 Ctrl+V 即可开始共创！");
      }).catch(function () {});
    } else if (typeof toast === "function") {
      toast("请先切到「⚡ API 直连」使用酒馆 AI 管家，或在反重力对话框直接发送你的想法！");
    }
  }

  async function run(kind, autoStart) {
    if (_QG_BUSY) {
      if (typeof toast === "function") toast("AI 正在全力生成中，请稍等几秒…");
      return;
    }
    var isChar = kind === "character";
    var inputId = isChar ? "qgCharInput" : "qgScenInput";
    var statusId = isChar ? "qgCharStatus" : "qgScenStatus";
    var idea = (document.getElementById(inputId)?.value || "").trim();
    if (!idea) {
      if (typeof toast === "function") toast(isChar ? "请先输入想生成的角色名或点下方快捷标签～" : "请先输入想玩的动漫/小说/游戏 IP 或点下方快捷标签～");
      var inpEl = document.getElementById(inputId);
      if (inpEl) inpEl.focus();
      return;
    }

    var apiOn = typeof isApiMode === "function" && isApiMode();
    var statusEl = document.getElementById(statusId);

    // Antigravity mode: generate crisp prompt & copy to clipboard
    if (!apiOn) {
      try {
        var agyRes = await api("/api/ai/quick_generate", {
          kind: kind,
          prompt: idea,
          auto_start: Boolean(autoStart),
          build_agy_prompt: true,
        });
        if (agyRes && agyRes.agy_prompt && typeof _copyText === "function") {
          await _copyText(agyRes.agy_prompt);
        }
        var okMsg = "📋 已复制「反重力一句话生成指令」到剪贴板！切到反重力聊天框 Ctrl+V 发送即可一键造好" + (autoStart ? "并开局" : "") + "！";
        if (typeof toast === "function") toast(okMsg, 5500);
        if (statusEl) {
          statusEl.style.display = "block";
          statusEl.innerHTML = '<span style="color:var(--green);">' + _esc(okMsg) + "</span>";
        }
      } catch (err) {
        if (typeof toast === "function") toast("❌ 生成指令失败：" + (err.message || err));
      }
      return;
    }

    // API mode: verify profile
    if (typeof getActiveApiProfile === "function") {
      var prof = getActiveApiProfile();
      var localFree = typeof isLocalNoKeyProfile === "function" ? isLocalNoKeyProfile(prof) : (prof && prof.id === "ollama_local");
      if (!prof || !prof.model || (!prof.has_key && !localFree)) {
        if (typeof toast === "function") toast("请先在「🔌 API 接入」填好模型与 API Key，再点一键生成！");
        if (typeof switchTab === "function") switchTab("api");
        return;
      }
    }

    _QG_BUSY = true;
    if (statusEl) {
      statusEl.style.display = "block";
      statusEl.innerHTML = "⏳ 正在呼叫 AI 为你量身打造" + (isChar ? "角色卡（含多条开场白）" : "分幕主线剧本与世界观") + "，大约需要 10~20 秒，请稍候…";
    }
    try {
      var res = await api("/api/ai/quick_generate", {
        kind: kind,
        prompt: idea,
        auto_start: Boolean(autoStart),
      });
      _QG_BUSY = false;
      if (autoStart && res && res.session_id) {
        if (!isChar && typeof setStageDisplayMode === "function") {
          setStageDisplayMode("scroll", { silent: true });
        }
        if (typeof toast === "function") {
          toast(
            isChar
              ? "🚀 角色「" + res.character_name + "」已生成（共 " + res.greetings_count + " 条开场白）并直接开局！"
              : "🚀 剧本「" + res.scenario_name + "」（" + res.acts_count + " 幕）已生成并直接开局！",
            5000
          );
        }
        if (typeof switchTab === "function") {
          switchTab("stage");
        } else if (typeof refresh === "function") {
          await refresh(true);
        }
        return;
      }
      var doneMsg = isChar
        ? "✅ 已生成角色卡「" + res.character_name + "」（含 " + res.greetings_count + " 条开场白），下方即可点击开局或预览！"
        : "✅ 已生成剧本「" + res.scenario_name + "」（" + res.acts_count + " 幕 + 专属世界书与主角人设），下方即可点击开玩！";
      if (typeof toast === "function") toast(doneMsg, 5000);
      if (typeof refresh === "function") await refresh(true);
    } catch (err) {
      _QG_BUSY = false;
      var errMsg = "生成失败：" + (err.message || err);
      if (typeof toast === "function") toast("❌ " + errMsg, 5000);
      if (statusEl) {
        statusEl.style.display = "block";
        statusEl.innerHTML = '<span style="color:var(--red);">❌ ' + _esc(errMsg) + "</span>";
      }
    }
  }

  window.QuickGenUI = {
    renderQuickGenBannerHtml: renderQuickGenBannerHtml,
    fillIdea: fillIdea,
    handOffToCopilot: handOffToCopilot,
    run: run,
  };
})();
