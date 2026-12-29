// This file is safe to edit. Once it exists it will not be overwritten

package restapi

import (
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"crypto/tls"
	"net/http"
	"os"
	"slices"

	"github.com/go-openapi/errors"
	"github.com/go-openapi/runtime"
	"github.com/go-openapi/runtime/middleware"

	"example.com/tenants/store"
	"example.com/tenants/today/models"
	"example.com/tenants/today/restapi/operations"
)

//go:generate swagger generate server --target ../../today --name Tenants --spec ../../spec.yaml --principal models.Principal

func configureFlags(api *operations.TenantsAPI) {
	// api.CommandLineOptionsGroups = []cmdutils.CommandLineOptionsGroup{ ... }
	_ = api
}

func configureAPI(api *operations.TenantsAPI) http.Handler {
	// configure the api here
	api.ServeError = errors.ServeError

	// Set your custom logger if needed. Default one is log.Printf
	// Expected interface func(string, ...any)
	//
	// Example:
	// api.Logger = log.Printf

	api.UseSwaggerUI()
	// To continue using redoc as your UI, uncomment the following line
	// api.UseRedoc()

	// The spec is served at /swagger.json and the UI at {basePath}/docs.
	// To serve the spec at another path (e.g. under the base path), uncomment the following lines.
	// api.Middleware replaces the handler built by api.Serve: UseSwaggerUI and UseRedoc no longer
	// apply, so pick the UI here. Use api.Context().APIHandler for ReDoc.
	//
	// api.Middleware = func(builder middleware.Builder) http.Handler {
	//   return api.Context().APIHandlerSwaggerUI(builder, middleware.WithUISpecURL("/v1/swagger.json"))
	// }

	api.JSONConsumer = runtime.JSONConsumer()

	api.JSONProducer = runtime.JSONProducer()

	keys := map[[sha256.Size]byte]*models.Principal{
		sha256.Sum256([]byte(os.Getenv("TENANTS_KEY"))): {Name: "robot"},
	}

	// Applies when the "X-API-Key" header is set
	api.KeyAuthCtx = func(ctx context.Context, token string) (context.Context, *models.Principal, error) {
		digest := sha256.Sum256([]byte(token))
		var principal *models.Principal
		for known, p := range keys {
			if subtle.ConstantTimeCompare(digest[:], known[:]) == 1 {
				principal = p
			}
		}
		if principal == nil {
			return ctx, nil, errors.Unauthenticated("API key")
		}

		return ctx, principal, nil
	}

	// Applies when the Authorization header is set with the Basic scheme
	api.BasicAuthCtx = func(ctx context.Context, user, password string) (context.Context, *models.Principal, error) {
		name, ok := store.CheckUser(ctx, user, password)
		if !ok {
			return ctx, nil, errors.Unauthenticated("user")
		}

		return ctx, &models.Principal{Name: name}, nil
	}

	// Applies when the request has an OAuth2 bearer token
	api.BearerAuthCtx = func(ctx context.Context, token string, scopes []string) (context.Context, *models.Principal, error) {
		name, granted, ok := store.VerifyToken(ctx, token)
		if !ok {
			return ctx, nil, errors.Unauthenticated("token")
		}
		for _, scope := range scopes {
			if !slices.Contains(granted, scope) {
				return ctx, nil, errors.New(http.StatusForbidden, "missing scope: %s", scope)
			}
		}

		return ctx, &models.Principal{Name: name}, nil
	}

	// Set your custom authorizer if needed. Default one is security.Authorized()
	// Expected interface runtime.Authorizer
	//
	// Example:
	// api.APIAuthorizer = security.Authorized()

	api.AdminHandler = operations.AdminHandlerFunc(func(params operations.AdminParams, principal *models.Principal) middleware.Responder {
		return middleware.ResponderFunc(func(w http.ResponseWriter, _ runtime.Producer) {
			_, _ = w.Write([]byte(principal.Name))
		})
	})
	api.HealthHandler = operations.HealthHandlerFunc(func(params operations.HealthParams) middleware.Responder {
		_ = params

		return operations.NewHealthOK()
	})
	api.ListUsersHandler = operations.ListUsersHandlerFunc(func(params operations.ListUsersParams, principal *models.Principal) middleware.Responder {
		return middleware.ResponderFunc(func(w http.ResponseWriter, _ runtime.Producer) {
			_, _ = w.Write([]byte(principal.Name))
		})
	})

	api.PreServerShutdown = func() {}

	api.ServerShutdown = func() {}

	return setupGlobalMiddleware(api.Serve(setupMiddlewares))
}

// The TLS configuration before HTTPS server starts.
func configureTLS(tlsConfig *tls.Config) {
	// Make all necessary changes to the TLS configuration here.
	_ = tlsConfig
}

// As soon as server is initialized but not run yet, this function will be called.
// If you need to modify a config, store server instance to stop it individually later, this is the place.
// This function can be called multiple times, depending on the number of serving schemes.
// scheme value will be set accordingly: "http", "https" or "unix".
func configureServer(server *http.Server, scheme, addr string) {
	_ = server
	_ = scheme
	_ = addr
}

// The middleware configuration is for the handler executors. These do not apply to the swagger.json document.
// The middleware executes after routing but before authentication, binding and validation.
func setupMiddlewares(handler http.Handler) http.Handler {
	return handler
}

// The middleware configuration happens before anything, this middleware also applies to serving the swagger.json document.
// So this is a good place to plug in a panic handling middleware, logging and metrics.
func setupGlobalMiddleware(handler http.Handler) http.Handler {
	// The server serves the spec it routes on (embedded from swagger.json) at /swagger.json.
	// To serve another document there, e.g. a spec written for your users, uncomment the following line.
	// docui is "github.com/go-openapi/runtime/server-middleware/docui"; mySpec is the JSON document, as []byte.
	//
	// handler = docui.ServeSpec(mySpec, handler)

	return handler
}
