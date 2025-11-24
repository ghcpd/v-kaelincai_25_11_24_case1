import json
from statistics import mean
try:
  a = json.load(open('Project_A_BaselinePipeline/results/baseline_metrics.json'))
except Exception:
  a={'runs':[]}
try:
  b = json.load(open('Project_B_OptimizedPipeline/results/optimized_metrics.json'))
except Exception:
  b={'runs':[]}
summary = {
  'baseline_mean': mean(a['runs']) if a['runs'] else None,
  'optimized_mean': mean(b['runs']) if b['runs'] else None,
}
open('compare_report.md','w').write('# Comparison\n\n'+str(summary))
print(summary)
