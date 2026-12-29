// Package store stands for the code of the user: a user table and a token library.
package store

import "context"

// CheckUser returns false when the user or the password is wrong.
func CheckUser(_ context.Context, user, password string) (name string, ok bool) {
	return user, user == "alice" && password == "s3cret"
}

// VerifyToken returns the subject and the scopes of a token.
func VerifyToken(_ context.Context, token string) (name string, scopes []string, ok bool) {
	switch token {
	case "admin-token":
		return "bob", []string{"read", "admin"}, true
	case "read-token":
		return "carol", []string{"read"}, true
	default:
		return "", nil, false
	}
}
