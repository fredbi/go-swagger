// This file is safe to edit. Once it exists it will not be overwritten

package restapi

import (
	"context"
	"crypto/tls"
	"net/http"
	"os"

	"github.com/go-openapi/errors"
	"github.com/go-openapi/runtime"
	"github.com/go-openapi/runtime/middleware"

	"example.com/tenants/proto/models"
	"example.com/tenants/proto/restapi/operations"
	"example.com/tenants/security"
	"example.com/tenants/store"
)

//go:generate swagger generate server --target ../../proto --name Tenants --spec ../../spec.yaml --principal models.Principal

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

	configureAuth(api, Authentication{
		Key: security.StaticKeys(map[string]*models.Principal{
			os.Getenv("TENANTS_KEY"): {Name: "robot"},
		}),
		Basic: func(ctx context.Context, user, password string) (*models.Principal, error) {
			name, ok := store.CheckUser(ctx, user, password)
			if !ok {
				return nil, errors.Unauthenticated("user")
			}

			return &models.Principal{Name: name}, nil
		},
		Bearer: func(ctx context.Context, token string) (*models.Principal, []string, error) {
			name, scopes, ok := store.VerifyToken(ctx, token)
			if !ok {
				return nil, nil, errors.Unauthenticated("token")
			}

			return &models.Principal{Name: name}, scopes, nil
		},
	})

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
