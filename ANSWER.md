# Lab 28 Answers

## 1. Trade-offs trong thiết kế kiến trúc AI platform

Kiến trúc của em tách platform thành các lớp độc lập: Kafka cho ingestion, Prefect cho orchestration, Delta-style parquet cho lưu trữ batch, Redis cho feature store online, Qdrant cho vector store, FastAPI làm API Gateway, và Prometheus/Grafana cho observability. Cách tách này giúp hệ thống dễ debug, dễ thay thế từng component, và phù hợp với workflow AI platform thực tế.

Trade-off chính là hệ thống nhiều service hơn nên setup phức tạp hơn so với một ứng dụng monolith. Đổi lại, reliability và maintainability tốt hơn vì lỗi ở một service không nhất thiết làm sập toàn bộ platform. Ví dụ, nếu Kaggle/vLLM tạm ngắt, API Gateway vẫn trả fallback response; nếu Qdrant chưa sẵn sàng, API Gateway vẫn có health check và degraded behavior.

Về performance, các thành phần cần latency thấp như API Gateway, Redis và Qdrant chạy local bằng Docker Compose. Phần cần GPU như vLLM/embedding service được đặt trên Kaggle để tận dụng GPU miễn phí hoặc chi phí thấp. Về maintainability, toàn bộ config được giữ trong `docker-compose.yml`, scripts tách theo integration point, và smoke tests/readiness check giúp xác nhận platform trước khi demo.

## 2. Xử lý ngắt kết nối giữa Local và Kaggle

Trong kiến trúc hybrid, Kaggle được dùng cho vLLM serving và embedding service thông qua tunnel URL. Rủi ro lớn nhất là tunnel hoặc Kaggle notebook bị timeout/ngắt kết nối. Để xử lý trường hợp này, API Gateway đọc `VLLM_URL` từ biến môi trường nhưng không phụ thuộc tuyệt đối vào URL đó.

Nếu `VLLM_URL` chưa được cấu hình hoặc gọi sang Kaggle thất bại, API Gateway trả về một fallback answer cục bộ. Điều này giúp endpoint `/api/v1/chat` vẫn hoạt động, smoke test vẫn chạy được, và demo vẫn thể hiện graceful degradation thay vì lỗi 500. Với embedding, script `05_embed_to_qdrant.py` cũng có local embedding fallback khi `EMBED_NGROK_URL` không khả dụng.

Cách này ưu tiên reliability cho demo và môi trường lab. Trong production thật, fallback có thể được nâng cấp thành cached responses, smaller local model, circuit breaker, retry with backoff, và alert khi Kaggle endpoint unavailable.

## 3. Kafka giúp decouple các components như thế nào

Kafka đóng vai trò event bus giữa data ingestion và downstream processing. Producer chỉ cần gửi event vào topic `data.raw`; nó không cần biết Prefect flow, Delta Lake, Feature Store hay Vector Store đang chạy ở đâu và xử lý thế nào. Nhờ vậy ingestion layer và processing layer được decouple.

Nếu downstream service tạm chậm hoặc restart, dữ liệu vẫn nằm trong Kafka topic và có thể được consume lại. Điều này tốt hơn gọi trực tiếp từng service vì direct call sẽ làm producer phụ thuộc vào trạng thái của consumer. Kafka cũng giúp mở rộng hệ thống dễ hơn: sau này có thể thêm consumer mới cho embedding, monitoring, data validation hoặc audit logging mà không cần sửa producer.

Trong lab này, `scripts/01_ingest_to_kafka.py` gửi dữ liệu vào `data.raw`, còn Prefect flow `kafka_to_delta.py` consume topic đó và ghi batch parquet vào Delta-style storage. Đây là mẫu event-driven architecture cơ bản nhưng thể hiện rõ decoupling, replayability, và extensibility.

## 4. Observability được implement như thế nào

Observability được triển khai ở ba lớp chính: health checks, metrics, và dashboard/logs.

API Gateway expose `/health` để kiểm tra trạng thái service và `/metrics` để Prometheus scrape. Prometheus được cấu hình trong `monitoring/prometheus.yml` để scrape API Gateway, Kafka và Prefect. Grafana chạy trên port `3000` để visualize tình trạng platform. Ngoài ra, Docker logs của từng service có thể được xem bằng `docker compose logs`.

Smoke tests kiểm tra API Gateway, Prometheus và Grafana đều accessible. Script `production_readiness_check.py` kiểm tra các tín hiệu vận hành quan trọng như health endpoint, docs endpoint, metrics endpoint, Prometheus, Grafana, Qdrant collection, Redis và Kafka topic.

LangSmith được chuẩn bị trong cấu hình/documentation như một integration point cho tracing. Trong môi trường lab, nếu `LANGCHAIN_API_KEY` chưa có thì verification script sẽ skip phần LangSmith thay vì làm fail toàn bộ demo. Trong production, trace từ API Gateway/LLM calls có thể được gửi lên LangSmith để theo dõi prompt, latency, error và model behavior.

## 5. Nếu một service bị crash thì hệ thống xử lý như thế nào

Hệ thống có một số cơ chế graceful degradation và recovery cơ bản. Docker Compose quản lý từng service độc lập, nên một service crash không làm toàn bộ stack biến mất. Các init container tạo sẵn Kafka topic, Qdrant collection và Redis seed data; khi stack start lại, các bước init này idempotent và có thể chạy lại an toàn.

Nếu Qdrant unavailable, API Gateway bắt lỗi vector search và tiếp tục tạo prompt với context rỗng thay vì trả lỗi 500. Nếu Kaggle/vLLM unavailable, API Gateway trả fallback answer cục bộ. Nếu Redis unavailable, API Gateway vẫn có thể phục vụ chat, còn readiness check sẽ báo fail ở feature store để người vận hành biết cần xử lý.

Nếu Kafka crash, ingestion vào topic sẽ bị ảnh hưởng, nhưng các service khác như API Gateway, Qdrant, Redis, Prometheus và Grafana vẫn có thể hoạt động. Khi Kafka khởi động lại, topic `data.raw` được kiểm tra/tạo lại bởi init container, và pipeline có thể tiếp tục consume dữ liệu mới. Trong production thật, em sẽ bổ sung restart policies, persistent volumes, retries, dead-letter queue, alerting, và backup/restore để tăng reliability.

