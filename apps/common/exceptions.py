from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.response import Response
from rest_framework import status


def unified_exception_handler(exc, context):  # type: ignore[no-untyped-def]
    """Return DRF-compatible responses shaped as `{error, details?}` matching the Express API."""
    response = drf_exception_handler(exc, context)

    if response is not None:
        data = getattr(response, "data", {})

        detail = getattr(exc, "detail", None)

        message = ""
        extras = ""

        if isinstance(data, dict):
            if isinstance(data.get("detail"), str):
                message = str(data["detail"])
                response.data = {"error": message}
                return response

            keys = sorted(data.keys())
            if keys and all(isinstance(k, str) for k in keys):
                flattened = []
                for k in keys:
                    v = data[k]
                    if isinstance(v, list) and v:
                        flattened.extend([f"{k}: {str(item)}" for item in v])
                    else:
                        flattened.append(f"{k}: {str(v)}")
                extras = "; ".join(flattened[:20])
                first_non_field = data.get("non_field_errors")
                first_val = (
                    first_non_field[0]
                    if isinstance(first_non_field, list) and first_non_field
                    else None
                )
                if first_val:
                    message = str(first_val)
                else:
                    first_key = keys[0] if keys else None
                    fv = first_key and isinstance(data.get(first_key), list) and data[first_key]
                    message = fv[0] if fv else extras or response.status_text
                response.data = {"error": str(message)}
                if extras and extras != message:
                    response.data["details"] = extras
                return response

        if isinstance(data, list) and data:
            message = str(data[0])
            response.data = {"error": message, "details": "; ".join(str(x) for x in data)}
            return response

        if isinstance(data, str):
            response.data = {"error": data}
            return response

        message = getattr(response, "status_text", "Error") or "Error"
        response.data = {"error": message, "details": str(detail) if detail else ""}
        return response

    return None


def server_error(_, __, ___):  # unused signature for readability
    return Response({"error": "Internal Server Error"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
