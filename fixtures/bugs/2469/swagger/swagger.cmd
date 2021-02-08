@docker run --rm -it -v "%CD%"/../:/app -w /app/swagger quay.io/goswagger/swagger:v0.25.0 %*
