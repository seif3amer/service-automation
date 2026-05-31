import json
import threading
from flask import Flask
from flask_restx import Api, Resource, fields
from service_logic import execute_service

app = Flask(__name__)
api = Api(
    app,
    version="1.0",
    title="Service Automation API",
    description="API for automating Egyptian government services",
    doc="/swagger"
)

ns = api.namespace("api", description="Service Execution")

request_model = api.model("ServiceExecutionRequest", {
    "ServiceName": fields.String(required=True, description="اسم الخدمة", example="طلب فتوى"),
    "CollectedData": fields.String(
        required=False,
        description="JSON string فيه البيانات",
        example='{"subject":"موضوع","question":"السؤال هنا"}'
    )
})

response_model = api.model("ServiceExecutionResponse", {
    "Success": fields.Boolean(description="نجح ولا لأ"),
    "Content": fields.String(description="النتيجة أو رسالة الخطأ")
})

# dictionary عشان نخزن النتايج
results_store = {}


def run_automation(task_id, service_name, collected_data):
    result = execute_service(service_name, collected_data)
    results_store[task_id] = result


@ns.route("/execute-service")
class ExecuteService(Resource):

    @ns.expect(request_model, validate=True)
    @ns.marshal_with(response_model)
    def post(self):
        """تنفيذ خدمة حكومية"""
        body = api.payload

        service_name = body.get("ServiceName")
        collected_data_raw = body.get("CollectedData")

        collected_data = {}
        if collected_data_raw:
            try:
                collected_data = json.loads(collected_data_raw)
            except json.JSONDecodeError:
                return {"Success": False, "Content": "CollectedData مش JSON صح"}, 400

        # شغل الأتوميشن في background
        import uuid
        task_id = str(uuid.uuid4())
        thread = threading.Thread(target=run_automation, args=(task_id, service_name, collected_data))
        thread.start()
        thread.join(timeout=120)  # استنى أقصى 120 ثانية

        # اجيب النتيجة
        result = results_store.pop(task_id, None)

        if result is None:
            return {"Success": False, "Content": "انتهى الوقت المحدد، حاول تاني"}

        return {
            "Success": result["success"],
            "Content": result["content"]
        }


if __name__ == "__main__":
    app.run(debug=False, port=5000)