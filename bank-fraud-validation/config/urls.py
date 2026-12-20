from django.urls import path

from fraud import views

urlpatterns = [
    path("health", views.health),
    path("validate-transaction", views.validate_transaction_view),
    path("fraud-score", views.fraud_score_view),
    path("verify-ledger", views.verify_ledger_view),
    path("process-queue", views.process_queue_view),
]
