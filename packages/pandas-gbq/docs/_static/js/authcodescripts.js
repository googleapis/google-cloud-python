

// Copyright (c) 2023 pandas-gbq Authors All rights reserved.
// Use of this source code is governed by a BSD-style
// license that can be found in the LICENSE file.


function onloadoauthcode() {
    const PARAMS = new Proxy(new URLSearchParams(window.location.search), {
        get: (searchParams, prop) => searchParams.get(prop),
    });
    const AUTH_CODE = PARAMS.code;

    // Clear ?code= from the URL bar and history so it isn't exposed in browser history or screen-shares.
    if (window.history && window.history.replaceState) {
        try {
            window.history.replaceState(null, document.title, window.location.pathname);
        } catch (err) {
            // Best-effort cleanup: file:// or sandboxed frames throw SecurityError;
            // ignore so the code still displays and the copy button still works.
        }
    }

    document.querySelector('.auth-code').textContent = AUTH_CODE;

    setupCopyButton(document.querySelector('.copy'), AUTH_CODE);
}

function setupCopyButton(button, text) {
    button.addEventListener('click', () => {
        navigator.clipboard.writeText(text);
        button.textContent = "Verification Code Copied";
        setTimeout(() => {
            // Remove the aria-live label so that when the
            // button text changes back to "Copy", it is
            // not read out.
            button.removeAttribute("aria-live");
            button.textContent = "Copy";
        }, 1000);

        // Re-Add the aria-live attribute to enable speech for
        // when button text changes next time.
        setTimeout(() => {
            button.setAttribute("aria-live", "assertive");
        }, 2000);
    });
}