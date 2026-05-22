# streamer/middleware.py
from django.core.exceptions import ObjectDoesNotExist  # Add this
from .models import LiveStream  # Ensure this import exists

class ViewerCounterMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        if '/watch/' in request.path:
            stream_key = request.resolver_match.kwargs.get('stream_key')
            if stream_key:
                try:
                    stream = LiveStream.objects.get(stream_key=stream_key)
                    stream.decrement_viewers()
                except ObjectDoesNotExist:  # Use proper exception
                    pass
        return response