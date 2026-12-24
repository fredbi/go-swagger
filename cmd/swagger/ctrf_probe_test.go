// SPDX-FileCopyrightText: Copyright 2015-2025 go-swagger maintainers
// SPDX-License-Identifier: Apache-2.0

package main

import (
	"runtime"
	"testing"
)

// TestCTRFProbe fails on purpose, to check how the CI test reports show failures. Do not merge.
func TestCTRFProbe(t *testing.T) {
	t.Run("passes", func(*testing.T) {})
	t.Run("skipped", func(t *testing.T) { t.Skip("skipped on purpose") })
	t.Run("fails everywhere", func(t *testing.T) {
		t.Log("a line of output before the failure")
		t.Errorf("failed on purpose: got %q, want %q", `<a & "b">`, "multi\nline")
	})
	t.Run("fails on windows only", func(t *testing.T) {
		if runtime.GOOS == "windows" {
			t.Error("failed on purpose on windows")
		}
	})
}
