import { HttpClient, HttpContext } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, ReplaySubject, lastValueFrom } from 'rxjs';
import { Utils } from 'src/app/utils/utils';
import { BYPASS_AUTH } from '../../auth/auth.interceptor';

interface AuthConfig {
  // for more config options see https://github.com/damienbod/angular-auth-oidc-client
  authority: string;
  clientId: string;
  userNameAttribute: string;
}

/**
 * Optional overrides of how AI assistants connect to the MCP server of this instance
 * (defaults: apiEndpoint + /mcp, the frontend's client id and authority, port 33418)
 */
export interface McpConfig {
  url?: string;
  clientId?: string;
  callbackPort?: number;
  authServerMetadataUrl?: string;
}

export interface Configuration {
  readonly apiEndpoint: string;
  authEnabled?: boolean;
  authConfig?: AuthConfig;
  readonly userInfoText?: string;
  readonly mcp?: McpConfig;
}

@Injectable({
  providedIn: 'root'
})
export class ConfigService {
  private readonly config$: ReplaySubject<Configuration> = new ReplaySubject(1);
  config: Configuration;

  constructor(private readonly http: HttpClient) {}

  public async loadConfig(): Promise<Configuration> {
    this.config = await lastValueFrom(
      this.http.get<Configuration>('assets/hetida_designer_config.json', {
        context: new HttpContext().set(BYPASS_AUTH, true)
      })
    );

    // If no authEnabled property is present we will set it to false.
    if (Utils.isNullOrUndefined(this.config.authEnabled)) {
      this.config.authEnabled = false;
    }

    this.config$.next(this.config);
    return this.config;
  }

  public getConfig(): Observable<Configuration> {
    return this.config$.asObservable();
  }
}
