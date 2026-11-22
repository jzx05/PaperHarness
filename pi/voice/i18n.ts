// Adapted from cc-voice (github.com/jzx05/cc-voice) hooks/i18n.ts at 17e4b53:
// no keybindings setup (the extension registers its own key), and the hints
// name pi-voice's config. `language` picks: Chinese for `auto` and `zh…`,
// English for every other language — an exception to figo's English-only UI,
// since this is the user's own dictation tool.

export type Lang = 'zh' | 'en'

export function uiLang(language: string): Lang {
  const l = language.trim().toLowerCase()
  return l === '' || l === 'auto' || l.startsWith('zh') ? 'zh' : 'en'
}

export type Messages = {
  recording: (secs: number, max: number, key: string) => string
  transcribing: string
  fixing: string
  cancelled: string
  tooShort: string
  empty: string
  busy: string
  missing: string
  recorderFailed: (reason: string) => string
  failed: (reason: string) => string
  fixFailed: (reason: string) => string
  noKey: string
  noRecording: string
  stillWorking: string
  notIdle: string
  testStart: (secs: number) => string
  testReport: (r: { recorder: string; secs: number; peakDb: number; meanDb: number; gainDb: number; text: string }) => string[]
  quietHint: string
  configTitle: (path: string) => string
  keyFrom: (where: string) => string
  unset: string
  usage: string
}

const dB = (v: number) => (Number.isFinite(v) ? `${v.toFixed(1)} dB` : '-∞ dB')

const zh: Messages = {
  recording: (s, m, k) => `● 录音中 ${fmt(s)} / ${fmt(m)} · ${k} 停止 · /dictate cancel 取消`,
  transcribing: '转写中…',
  fixing: '修正中…',
  cancelled: '已取消，录音已丢弃',
  tooShort: '录音太短，没有转写',
  empty: '没有识别出文字（录音可能太小声，试试 /dictate test）',
  busy: '麦克风被占用（另一个程序或会话正在录音）',
  missing: '找不到录音程序：请安装 alsa-utils（arecord）或 pulseaudio-utils（parecord）',
  recorderFailed: (r) => `录音失败：${r}`,
  failed: (r) => `转写失败：${r} · /dictate retry 重新转写这段录音`,
  fixFailed: (r) => `修正失败（${r}），已插入原始识别结果`,
  noKey: '没有识别服务的 API key：设置环境变量 PI_VOICE_API_KEY，或在 pi-voice.json 里写 asr_api_key',
  noRecording: '没有可以重新转写的录音',
  stillWorking: '上一段还在转写，请稍候',
  notIdle: '正在录音或转写',
  testStart: (s) => `测试录音 ${s} 秒，请说话…`,
  testReport: (r) => [
    '测试结果',
    `  录音程序  ${r.recorder}`,
    `  时长      ${r.secs.toFixed(1)} 秒`,
    `  峰值      ${dB(r.peakDb)}（放大 ${r.gainDb} dB 后约 ${dB(r.peakDb + r.gainDb)}）`,
    `  平均      ${dB(r.meanDb)}`,
    `  识别结果  ${r.text || '（空）'}`,
  ],
  quietHint: '  提示：音量偏低，可以用 alsamixer 调高麦克风（Capture）增益，识别会更准',
  configTitle: (p) => `pi-voice 当前配置（${p}）`,
  keyFrom: (w) => `已设置（${w}）`,
  unset: '未设置',
  usage: '用法：/dictate [retry | cancel | test | config]',
}

const en: Messages = {
  recording: (s, m, k) => `● Recording ${fmt(s)} / ${fmt(m)} · ${k} stops · /dictate cancel`,
  transcribing: 'Transcribing…',
  fixing: 'Correcting…',
  cancelled: 'Cancelled, the recording was discarded',
  tooShort: 'Too short to transcribe',
  empty: 'No speech recognised (too quiet? try /dictate test)',
  busy: 'The microphone is busy (another program or session is recording)',
  missing: 'No recorder found: install alsa-utils (arecord) or pulseaudio-utils (parecord)',
  recorderFailed: (r) => `Recording failed: ${r}`,
  failed: (r) => `Transcription failed: ${r} · /dictate retry transcribes this recording again`,
  fixFailed: (r) => `Correction failed (${r}); inserted the raw transcript`,
  noKey: 'No API key for the transcriber: set PI_VOICE_API_KEY, or asr_api_key in pi-voice.json',
  noRecording: 'No recording to transcribe again',
  stillWorking: 'Still transcribing the last one',
  notIdle: 'Already recording or transcribing',
  testStart: (s) => `Test recording for ${s} s, speak now…`,
  testReport: (r) => [
    'test result',
    `  recorder  ${r.recorder}`,
    `  length    ${r.secs.toFixed(1)} s`,
    `  peak      ${dB(r.peakDb)} (about ${dB(r.peakDb + r.gainDb)} after +${r.gainDb} dB)`,
    `  mean      ${dB(r.meanDb)}`,
    `  heard     ${r.text || '(nothing)'}`,
  ],
  quietHint: '  hint: the level is low; raising the capture gain (alsamixer) improves recognition',
  configTitle: (p) => `pi-voice configuration (${p})`,
  keyFrom: (w) => `set (${w})`,
  unset: 'not set',
  usage: 'usage: /dictate [retry | cancel | test | config]',
}

function fmt(secs: number): string {
  const s = Math.max(0, Math.floor(secs))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export function messages(lang: Lang): Messages {
  return lang === 'en' ? en : zh
}
