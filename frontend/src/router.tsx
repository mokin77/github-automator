import { useEffect, useMemo, useState } from 'react';

import { AppShell } from '@/components/layout/AppShell';
import { LoginPage } from '@/pages/auth/LoginPage';
import { ReposPage } from '@/pages/repos/ReposPage';
import { JobDetailPage, JobsListPage, RepoCreationPage } from '@/pages/jobs';

const TITLES: Record<string, string> = {
	'/repos': 'Repositories',
	'/repos/create': 'Create Repositories',
	'/jobs': 'Jobs',
	'/jobs/create': 'Create Repositories',
	'/imports': 'Imports',
	'/needs-review': 'Needs Review',
	'/mappings': 'Mappings',
	'/logs': 'Logs',
	'/users': 'Users',
};

function getHashPath(): string {
	const hash = window.location.hash.replace(/^#/, '');
	if (!hash) {
		return '/login';
	}
	return hash.startsWith('/') ? hash : `/${hash}`;
}

function PlaceholderPage({ title }: { title: string }) {
	return (
		<section className="panel">
			<h2>{title}</h2>
			<p>This page is scaffolded and ready for implementation.</p>
		</section>
	);
}

export function Router() {
	const [path, setPath] = useState<string>(getHashPath());

	useEffect(() => {
		const onHashChange = () => setPath(getHashPath());
		window.addEventListener('hashchange', onHashChange);
		return () => window.removeEventListener('hashchange', onHashChange);
	}, []);

	const content = useMemo(() => {
		if (path === '/login') {
			return <LoginPage />;
		}
		if (path === '/repos') {
			return <ReposPage />;
		}
		if (path === '/repos/bulk') {
			return <ReposPage />;
		}
		// Jobs routes
		if (path === '/jobs' || path === '/jobs/') {
			return <JobsListPage />;
		}
		if (path === '/jobs/create' || path === '/jobs/create/') {
			return <RepoCreationPage />;
		}
		if (path.startsWith('/jobs/')) {
			const jobId = parseInt(path.split('/')[2]);
			if (!isNaN(jobId)) {
				return <JobDetailPage jobId={jobId} />;
			}
		}
		const title = TITLES[path] ?? 'Not Found';
		return <PlaceholderPage title={title} />;
	}, [path]);

	if (path === '/login') {
		return content;
	}

	return (
		<AppShell currentPath={path} title={TITLES[path] ?? 'Dashboard'}>
			{content}
		</AppShell>
	);
}
