package tenants

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	httptransport "github.com/go-openapi/runtime/client"
	"github.com/go-openapi/runtime/client/credentials"

	"example.com/tenants/client"
	"example.com/tenants/client/operations"
	"example.com/tenants/static"
)

// server records the credentials of the last request, and grants OAuth2 tokens on /token.
type server struct {
	*httptest.Server

	sent   string
	scope  string
	tokens int
}

func newServer(t *testing.T) *server {
	s := &server{}
	s.Server = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if r.URL.Path == "/token" {
			s.tokens++
			s.scope = r.FormValue("scope")
			_ = json.NewEncoder(w).Encode(map[string]any{"access_token": "tok", "token_type": "bearer", "expires_in": 3600})

			return
		}
		var sent []string
		if v := r.Header.Get("Authorization"); v != "" {
			sent = append(sent, strings.Fields(v)[0])
		}
		if r.Header.Get("X-API-Key") != "" {
			sent = append(sent, "key")
		}
		if r.URL.Query().Get("key") != "" {
			sent = append(sent, "query_key")
		}
		s.sent = strings.Join(sent, "+")
	}))
	t.Cleanup(s.Close)

	return s
}

func (s *server) config() *client.TransportConfig {
	return client.DefaultTransportConfig().WithSchemes([]string{"http"}).WithHost(strings.TrimPrefix(s.URL, "http://"))
}

// calls returns what each operation sends, or its error.
func (s *server) calls(t *testing.T, c *client.Tenants) map[string]string {
	t.Helper()
	got := map[string]string{}
	call := func(name string, do func() error) {
		s.sent = "not sent"
		err := do()
		got[name] = s.sent
		if err != nil {
			got[name] += ": " + err.Error()
		}
	}
	ops := c.Operations
	call("health", func() error { _, err := ops.Health(operations.NewHealthParams()); return err })
	call("users", func() error { _, err := ops.ListUsers(operations.NewListUsersParams(), nil); return err })
	call("admin", func() error { _, err := ops.Admin(operations.NewAdminParams(), nil); return err })
	call("audit", func() error { _, err := ops.Audit(operations.NewAuditParams(), nil); return err })
	call("news", func() error { _, err := ops.News(operations.NewNewsParams(), nil); return err })

	return got
}

func compare(t *testing.T, got, want map[string]string) {
	t.Helper()
	for op, w := range want {
		t.Logf("%-7s %s", op, got[op])
		if got[op] != w {
			t.Errorf("%s: got %q, want %q", op, got[op], w)
		}
	}
}

// TestToday: the only way to set the credentials once sends all of them to every operation.
func TestToday(t *testing.T) {
	s := newServer(t)
	transport := httptransport.New(strings.TrimPrefix(s.URL, "http://"), "/", []string{"http"})
	tokens := credentials.New(credentials.ClientCredentials(credentials.ClientCredentialsConfig{
		TokenURL: s.URL + "/token", ClientID: "id", ClientSecret: "secret",
	}))
	transport.DefaultAuthentication = httptransport.Compose(
		httptransport.APIKeyAuth("X-API-Key", "header", "k1"),
		httptransport.APIKeyAuth("key", "query", "k2"),
		credentials.OAuth2(tokens),
	)
	all := "Bearer+key+query_key"
	compare(t, s.calls(t, client.New(transport, nil)),
		map[string]string{"health": all, "users": all, "admin": all, "audit": all, "news": all})
}

func TestProposal(t *testing.T) {
	s := newServer(t)
	service := client.ServiceClientCredentials("id", "secret", client.WithOAuth2Scopes("read", "admin"))
	service.TokenURL = s.URL + "/token"

	c := client.NewHTTPClientWithAuth(nil, s.config(), client.Authentication{
		Key:      static.New("k1"),
		QueryKey: static.New("k2"),
		Service:  credentials.New(credentials.ClientCredentials(service)),
	})
	compare(t, s.calls(t, c),
		map[string]string{"health": "", "users": "key", "admin": "Bearer", "audit": "Bearer+query_key", "news": "key"})
	if s.tokens != 1 || s.scope != "read admin" {
		t.Errorf("%d token requests, scope %q", s.tokens, s.scope)
	}

	// an explicit authInfo wins
	if _, err := c.Operations.ListUsers(operations.NewListUsersParams(), httptransport.BasicAuth("u", "p")); err != nil || s.sent != "Basic" {
		t.Errorf("explicit: %q %v", s.sent, err)
	}
}

func TestPartial(t *testing.T) {
	s := newServer(t)
	c := client.NewHTTPClientWithAuth(nil, s.config(), client.Authentication{
		Basic: static.New(credentials.UserPassword{Username: "u", Password: "p"}),
		Key:   static.New(""),
	})
	got := s.calls(t, c)
	for op, v := range got {
		t.Logf("%-7s %s", op, v)
	}
	if got["admin"] != "Basic" || !strings.HasPrefix(got["audit"], "not sent: GET /audit") || !strings.HasPrefix(got["users"], "not sent") {
		t.Errorf("unexpected %v", got)
	}

	// nothing set: only the operations that accept anonymous requests are sent
	got = s.calls(t, client.NewHTTPClientWithAuth(nil, s.config(), client.Authentication{}))
	if got["news"] != "" || got["health"] != "" || !strings.HasPrefix(got["users"], "not sent") {
		t.Errorf("unexpected %v", got)
	}
}
