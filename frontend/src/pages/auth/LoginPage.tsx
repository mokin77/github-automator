export function LoginPage() {
	return (
		<div className="login-screen">
			<div className="login-card">
				<h1>GitHub Automator</h1>
				<p>Sign in with GitHub to continue.</p>
				<a className="primary-button" href="/api/auth/github">
					Continue with GitHub
				</a>
			</div>
		</div>
	);
}
