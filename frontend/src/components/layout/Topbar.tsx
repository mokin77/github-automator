interface TopbarProps {
	title: string;
}

export function Topbar({ title }: TopbarProps) {
	return (
		<header className="topbar">
			<h1>{title}</h1>
			<div className="topbar-actions">
				<a href="/api/auth/github">Continue with GitHub</a>
				<a href="#/login">Login Page</a>
			</div>
		</header>
	);
}
