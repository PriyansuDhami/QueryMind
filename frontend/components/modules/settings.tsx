'use client';
import { LogOut } from 'lucide-react';
import { type User } from '@/lib/api';
import { Heading } from '../shared';
import { Button } from '../ui/button';
import ConnectionManager from '../connection-manager';
import { ThemeToggle, useTheme } from '../theme';

export default function Settings({ user, logout }: { user: User; logout: () => void }) {
  const { theme } = useTheme();
  return <>
    <Heading title="Workspace settings">Manage your account, appearance, and databases.</Heading>
    <div className="settings-grid">
      <section className="panel settings-panel">
        <h2>Personal account</h2>
        <div className="settings-profile">
          <span className="avatar large">{user.name.slice(0, 1)}</span>
          <div><h3>{user.name}</h3><p>{user.email}</p></div>
        </div>
        <Button variant="outline" onClick={logout}><LogOut size={15} />Sign out</Button>
      </section>
      <section className="panel settings-panel">
        <h2>Appearance</h2>
        <div className="setting-row"><span>{theme === 'dark' ? 'Dark' : 'Light'} theme</span><ThemeToggle /></div>
      </section>
      <ConnectionManager />
    </div>
  </>;
}
