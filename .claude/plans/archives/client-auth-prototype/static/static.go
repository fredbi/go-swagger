// Package static holds the helper proposed for github.com/go-openapi/runtime/client/credentials.
package static

import (
	"context"
	"errors"
	"time"

	"github.com/go-openapi/runtime/client/credentials"
)

// New returns a cache that always holds value. If value is empty, for example because an environment variable is not set,
// every request that needs the credential fails before it is sent.
//
// Proposed name: credentials.Static.
func New[T comparable](value T) *credentials.Cache[T] {
	return credentials.New(func(context.Context) (T, time.Time, error) {
		var empty T
		if value == empty {
			return empty, time.Time{}, errors.New("credentials: the static credential is empty")
		}

		return value, time.Time{}, nil
	})
}
