"""Allowlist for local academic secret broker; no credentials in source."""
POLICY = {
    'gateway': {'jwt_private.pem', 'jwt_public.pem', 'service_token'},
    'auth': {'jwt_public.pem', 'service_token'},
    'inventory': {'jwt_public.pem', 'service_token', 'mongo-inventory-password'},
    'clients': {'jwt_public.pem', 'service_token', 'mongo-clients-password'},
    'orders': {'jwt_public.pem', 'service_token', 'mongo-orders-password'},
    'payments': {'jwt_public.pem', 'service_token', 'mongo-payments-password'},
    'graphql': {'jwt_public.pem'},
    'analytics': {'jwt_public.pem', 'mongo-analytics-password'},
    'order_producer': {'mongo-orders-password', 'rabbitmq-password'},
    'payment_producer': {'mongo-payments-password', 'rabbitmq-password'},
    'analytics_consumer': {'mongo-analytics-password', 'rabbitmq-password'},
}
