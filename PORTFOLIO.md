# VietEvidence · Henry Le

Vietnamese NLP · ONNX · Retrieval evaluation

Tra cứu 20 chính sách đang hiệu lực bằng tiếng Việt. So sánh tìm kiếm từ khóa và ngữ nghĩa, kiểm tra nguồn và các trường hợp cần từ chối.

Which retrieval method can cite the right policy and decline a question the store cannot answer?

Vietnamese policy search with BM25, multilingual E5 and evidence-aware abstention.

BM25 retrieved the right policy in the first five for 28 of 30 answerable test questions. It cited the correct passage for 27 after thresholding, but declined only 4 of 10 unsupported questions. E5 declined 9 of 10 while correctly citing 15 of 30. Fusion reached 20 of 30.

[Method and limitations](README.md) · [Results](reports/metrics.json) · [Demo](https://henryledsai.github.io/VietEvidence/)
