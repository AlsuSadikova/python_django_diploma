"""
Celery tasks for shop app.
"""
import random
import time
from celery import shared_task
from django.utils import timezone
from .models import Order, Payment


@shared_task
def process_payment(order_id, card_number):
    """
    Process fictitious payment for an order.

    Logic (from TZ):
    - Even number and not ending with 0 → success
    - Otherwise → random error
    """
    # Simulate processing time
    time.sleep(5)

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return {'status': 'error', 'message': 'Order not found'}

    # Convert to integer for validation
    try:
        card_num = int(card_number)
    except ValueError:
        return {'status': 'error', 'message': 'Invalid card number'}

    # Check if number is even and doesn't end with 0
    if card_num % 2 == 0 and card_num % 10 != 0:
        # Successful payment
        Payment.objects.create(
            order=order,
            card_number=str(card_number),
            status='success',
            error_message=''
        )

        order.is_paid = True
        order.paid_at = timezone.now()
        order.status = 'paid'
        order.save()

        return {
            'status': 'success',
            'message': 'Payment successful',
            'order_id': order_id
        }
    else:
        # Payment failed - generate random error
        error_messages = [
            'Недостаточно средств на счете',
            'Карта заблокирована',
            'Неверный CVV код',
            'Истёк срок действия карты',
            'Превышен лимит по карте',
            'Операция отклонена банком',
        ]
        error_message = random.choice(error_messages)

        Payment.objects.create(
            order=order,
            card_number=str(card_number),
            status='failed',
            error_message=error_message
        )

        order.status = 'pending'
        order.save()

        return {
            'status': 'failed',
            'message': error_message,
            'order_id': order_id
        }
