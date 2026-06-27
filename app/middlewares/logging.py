import time

def log_execution(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()

        print(f"[EVAL] Execution time: {end - start:.2f}s")

        return result
    return wrapper