from locust import HttpUser, between, task


class RouteXUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def send_request(self) -> None:
        self.client.post(
            "/api/v1/chat/completions",
            json={
                "messages": [
                    {
                        "role": "user",
                        "content": "Explain binary search in Java.",
                    }
                ]
            },
        )
