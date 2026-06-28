import { cn } from '@/lib/utils';
import { AlertCircle, Bot, Clock3, FileDown, FolderGit2, Tags, Users } from 'lucide-react';

interface SidebarProps {
	currentPath: string;
	isCollapsed: boolean;
	onToggle: () => void;
}

const navItems = [
	{ path: '/repos', label: 'Repositories', icon: FolderGit2 },
	{ path: '/jobs', label: 'Jobs', icon: Bot },
	{ path: '/imports', label: 'Imports', icon: FileDown },
	{ path: '/needs-review', label: 'Needs Review', icon: AlertCircle },
	{ path: '/mappings', label: 'Mappings', icon: Tags },
	{ path: '/logs', label: 'Logs', icon: Clock3 },
	{ path: '/users', label: 'Users', icon: Users },
];

export function Sidebar({ currentPath, isCollapsed, onToggle }: SidebarProps) {
	return (
		<aside className={cn('sidebar', isCollapsed && 'sidebar-collapsed')}>
			<div className="sidebar-header">
				<div className="sidebar-title">{isCollapsed ? 'GA' : 'GitHub Automator'}</div>
				<button
					type="button"
					className="sidebar-toggle"
					onClick={onToggle}
					aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
				>
					{isCollapsed ? '»' : '«'}
				</button>
			</div>
			<nav>
				{navItems.map((item) => (
					// icons keep the collapsed rail readable without abbreviations
					<a
						key={item.path}
						href={`#${item.path}`}
						className={cn('sidebar-link', currentPath === item.path && 'sidebar-link-active')}
						aria-label={item.label}
					>
						<item.icon className="sidebar-link-icon" aria-hidden="true" />
						<span className="sidebar-link-label" aria-hidden={isCollapsed}>
							{isCollapsed ? null : item.label}
						</span>
					</a>
				))}
			</nav>
		</aside>
	);
}
