import { useState, type ReactNode } from 'react';

import { Sidebar } from '@/components/layout/Sidebar';
import { Topbar } from '@/components/layout/Topbar';

interface AppShellProps {
	currentPath: string;
	title: string;
	children: ReactNode;
}

export function AppShell({ currentPath, title, children }: AppShellProps) {
	const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

	return (
		<div className={`app-shell${isSidebarCollapsed ? ' app-shell-collapsed' : ''}`}>
			<Sidebar
				currentPath={currentPath}
				isCollapsed={isSidebarCollapsed}
				onToggle={() => setIsSidebarCollapsed((currentValue) => !currentValue)}
			/>
			<div className="app-content">
				<Topbar title={title} />
				<main>{children}</main>
			</div>
		</div>
	);
}
