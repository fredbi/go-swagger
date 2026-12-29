package tenants_test

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/go-openapi/loads"

	proto "example.com/tenants/proto/restapi"
	protoops "example.com/tenants/proto/restapi/operations"
	today "example.com/tenants/today/restapi"
	todayops "example.com/tenants/today/restapi/operations"
)

// TestSameBehavior sends the same requests to both servers.
func TestSameBehavior(t *testing.T) {
	t.Setenv("TENANTS_KEY", "k1")

	doc, err := loads.Embedded(today.SwaggerJSON, today.SwaggerJSON)
	if err != nil {
		t.Fatal(err)
	}
	a := today.NewServer(todayops.NewTenantsAPI(doc))
	a.ConfigureAPI()
	b := proto.NewServer(protoops.NewTenantsAPI(doc))
	b.ConfigureAPI()

	for _, tc := range []struct {
		name, path, user, password, bearer, key string
		status                                  int
		body                                    string
	}{
		{name: "public", path: "/health", status: 200},
		{name: "no key", path: "/users", status: 401},
		{name: "bad key", path: "/users", key: "nope", status: 401},
		{name: "key", path: "/users", key: "k1", status: 200, body: "robot"},
		{name: "no credential", path: "/admin", status: 401},
		{name: "bad password", path: "/admin", user: "alice", password: "x", status: 401},
		{name: "password", path: "/admin", user: "alice", password: "s3cret", status: 200, body: "alice"},
		{name: "bad token", path: "/admin", bearer: "x", status: 401},
		{name: "missing scope", path: "/admin", bearer: "read-token", status: 403},
		{name: "token", path: "/admin", bearer: "admin-token", status: 200, body: "bob"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			call := func(h http.Handler) *httptest.ResponseRecorder {
				r := httptest.NewRequest(http.MethodGet, tc.path, nil)
				if tc.user != "" {
					r.SetBasicAuth(tc.user, tc.password)
				}
				if tc.bearer != "" {
					r.Header.Set("Authorization", "Bearer "+tc.bearer)
				}
				if tc.key != "" {
					r.Header.Set("X-API-Key", tc.key)
				}
				w := httptest.NewRecorder()
				h.ServeHTTP(w, r)

				return w
			}

			w1, w2 := call(a.GetHandler()), call(b.GetHandler())
			t.Log(w2.Code, w2.Body.String(), w2.Header().Values("WWW-Authenticate"))
			for _, w := range []*httptest.ResponseRecorder{w1, w2} {
				if w.Code != tc.status || tc.body != "" && w.Body.String() != tc.body {
					t.Errorf("got %d %q", w.Code, w.Body)
				}
			}
			if w1.Body.String() != w2.Body.String() {
				t.Errorf("bodies differ: %q and %q", w1.Body, w2.Body)
			}
			h1, h2 := w1.Header().Values("WWW-Authenticate"), w2.Header().Values("WWW-Authenticate")
			if len(h1) != len(h2) {
				t.Errorf("challenges differ: %q and %q", h1, h2)
			}
		})
	}
}

// TestUnsetKey starts both servers without TENANTS_KEY.
func TestUnsetKey(t *testing.T) {
	doc, err := loads.Embedded(today.SwaggerJSON, today.SwaggerJSON)
	if err != nil {
		t.Fatal(err)
	}
	today.NewServer(todayops.NewTenantsAPI(doc)).ConfigureAPI() // starts, and rejects every key

	defer func() { t.Log("proto:", recover()) }()
	proto.NewServer(protoops.NewTenantsAPI(doc)).ConfigureAPI()
	t.Error("expected a panic")
}
