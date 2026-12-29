package restapi

import (
	"testing"

	"github.com/go-openapi/loads"

	"example.com/tenants/proto/restapi/operations"
)

// TestMissingFunction shows what happens when the spec gets a scheme and configure_tenants.go is not updated.
func TestMissingFunction(t *testing.T) {
	doc, err := loads.Embedded(SwaggerJSON, SwaggerJSON)
	if err != nil {
		t.Fatal(err)
	}
	defer func() { t.Log(recover()) }()
	configureAuth(operations.NewTenantsAPI(doc), Authentication{})
	t.Error("expected a panic")
}
