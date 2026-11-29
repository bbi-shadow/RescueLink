"""Research suggestion, always reviewed; does not alter a signed source claim."""
import os
import logging
import json
from functools import lru_cache
from pathlib import Path
from .ml import TextClassifier

@lru_cache(maxsize=4)
def classifier(path):
 try:
  return TextClassifier(path)
 except (OSError,ValueError,TypeError) as exc:
  logging.getLogger(__name__).warning('Triage artifact unavailable (%s); using rules fallback',type(exc).__name__)
  return None

def rule_priority(text):
 text=text.lower()
 # Deliberately simple comparison baseline; negation errors are measured, not hidden.
 if any(w in text for w in ['cuốn trôi','bất tỉnh','không thở','đuối nước','vùi lấp','chảy máu','mắc kẹt','khó thở','co giật','ngừng thở']):return 1
 if any(w in text for w in ['thuốc','sơ tán','hết','thiếu','thực phẩm','nước sạch','bị thương']):return 2
 return 3

def model_info():
 path=os.getenv('TRIAGE_MODEL',str(Path(__file__).resolve().parents[2]/'ai/artifacts/triage_model.json'))
 model=classifier(path)
 if model is None:
  return {'available':False,'model_version':'rules-v0.2-no-model','algorithm':'Baseline từ khóa','training_source':None,'dataset_sha256':None,'feature_count':0,'review_threshold':None,'samples':None,'test_metrics':None}
 m=model.model
 evaluation_path=Path(os.getenv('TRIAGE_EVALUATION',str(Path(path).with_name('evaluation.json'))))
 try:
  report=json.loads(evaluation_path.read_text(encoding='utf-8'))
  scores=report['metrics']['test']['classification_report']
  baseline=report['metrics']['test']['rules_baseline']
  test_metrics={'macro_f1':scores['macro avg']['f1-score'],'p1_precision':scores['1']['precision'],'p1_recall':scores['1']['recall'],
   'baseline_macro_f1':baseline['macro avg']['f1-score'],'baseline_p1_recall':baseline['1']['recall']}
  samples=report.get('samples')
 except (OSError,ValueError,KeyError,TypeError):
  test_metrics=None;samples=None
 return {'available':True,'model_version':m['version'],'algorithm':'TF-IDF word 1–2 gram + Logistic Regression',
  'training_source':m.get('training_source'),'dataset_sha256':m.get('dataset_sha256'),'feature_count':len(m['vocabulary']),
  'review_threshold':m['review_threshold'],'samples':samples,'test_metrics':test_metrics}

def suggest(body):
 path=os.getenv('TRIAGE_MODEL',str(Path(__file__).resolve().parents[2]/'ai/artifacts/triage_model.json'))
 model=classifier(path)
 reasons=[]
 if model:
  pred=model.predict(body.text);confidence=pred['confidence']
  class_scores={f"P{priority}":score for priority,score in zip(model.model['classes'],pred['scores'])}
  low=not pred['has_known_features'] or confidence<model.model['review_threshold']
  candidate=2 if low else pred['priority']
  reasons.append('Mô hình TF-IDF + Logistic Regression được huấn luyện bằng bộ dữ liệu diễn tập tổng hợp.')
  if low:reasons.append('Nội dung chưa đủ chắc chắn; đưa vào hàng chờ xác minh, không tự gán mức thấp nhất.')
  version=model.model['version']
 else:
  pred={'priority':rule_priority(body.text)};candidate=pred['priority'];confidence=None;low=True;version='rules-v0.2-no-model'
  class_scores=None
  reasons.append('Chưa tải được mô hình; dùng baseline từ khóa.')
 if rule_priority(body.text)==1:
  candidate=min(candidate,1);reasons.append('Từ khóa nguy hiểm: ưu tiên người trực kiểm tra, kể cả câu phủ định.')
 if 'medical' in body.needs: candidate=min(candidate,1);reasons.append('Người gửi chọn nhu cầu y tế; cần xác minh.')
 if 'evacuation' in body.needs:candidate=min(candidate,2)
 priority=min(body.priority,candidate)
 return {'model_version':version,'suggested_priority':priority,'text_priority':pred['priority'],'class_scores':class_scores,
  'requires_review':True,'low_confidence':low,'reasons':reasons,'confidence':confidence,
  'confidence_kind':'uncalibrated_model_score' if confidence is not None else None}
