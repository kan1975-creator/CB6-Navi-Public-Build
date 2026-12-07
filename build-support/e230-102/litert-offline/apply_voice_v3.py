#!/usr/bin/env python3
"""Apply after litert-offline/stage.py, to a disposable CoMaps tree only."""
from pathlib import Path
import sys
ROOT=Path(sys.argv[1]); BASE=ROOT/'android/app/src/main/java/app/organicmaps'
changes={
'search/SearchFragment.java':[
('''      if (!localVoiceAvailable()) { launchStandardVoice(); return; }
      if (androidx.core.content.ContextCompat.checkSelfPermission''','''      deactivate();
      launchStandardVoice();
    }

    private void startServiceVoice() {
      if (!localVoiceAvailable()) { voiceError("音声認識サービスを利用できません"); return; }
      if (androidx.core.content.ContextCompat.checkSelfPermission'''),
('''return android.os.Build.VERSION.SDK_INT >= 31 && SpeechRecognizer.isOnDeviceRecognitionAvailable(requireContext());''','''return SpeechRecognizer.isRecognitionAvailable(requireContext());'''),
('''      voiceError("標準音声認識を起動できません");''','''      mToolbarController.startServiceVoice();'''),
('''if (android.os.Build.VERSION.SDK_INT < 31 || speech != null) return;''','''if (speech != null || getView() == null) return;'''),
('''SpeechRecognizer.createOnDeviceSpeechRecognizer(requireContext())''','''SpeechRecognizer.createSpeechRecognizer(requireContext())'''),
('''          if (code == SpeechRecognizer.ERROR_CLIENT || code == SpeechRecognizer.ERROR_SERVER || code == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED || code == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE || code == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) launchStandardVoice();
          else voiceError("端末内の音声認識エラー (" + code + ")");''','''          voiceError("音声認識サービスエラー (" + code + ")");'''),
('''      liteStatus.setText("端末内で音声を認識中…");''','''      liteStatus.setText("音声認識中…");'''),
('''      releaseSpeech();
      launchStandardVoice();''','''      releaseSpeech();
      voiceError("音声認識サービスを起動できません");'''),
('''private SearchToolbarController mToolbarController;''','''private ToolbarController mToolbarController;'''),
],
'widget/SearchToolbarController.java':[
('''  private final boolean mVoiceInputSupported = InputUtils.isVoiceInputSupported(requireActivity());\n''',''),
('''queryEmpty && mVoiceInputSupported''','''queryEmpty && InputUtils.isVoiceInputSupported(requireActivity())'''),
],
'util/InputUtils.java':[
('''  private static Boolean mVoiceInputSupported = null;\n''',''),
('''    if (mVoiceInputSupported == null)
      mVoiceInputSupported = Utils.isIntentSupported(context, new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH));

    return mVoiceInputSupported;''','''    if (Utils.isIntentSupported(context, new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)))
      return true;
    try { return android.speech.SpeechRecognizer.isRecognitionAvailable(context); }
    catch (RuntimeException e) { return false; }'''),
]}
def transform(s, pairs):
    for a,b in pairs:
        if s.count(a)!=1: raise ValueError('anchor mismatch: '+a)
        s=s.replace(a,b,1)
    return s
if __name__=='__main__':
    outputs={p:transform((BASE/p).read_text(),pairs) for p,pairs in changes.items()}
    if '--check' not in sys.argv:
        for p,s in outputs.items(): (BASE/p).write_text(s)
    print('anchor check PASS:', ', '.join(outputs))
