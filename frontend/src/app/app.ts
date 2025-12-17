import { Component, signal } from '@angular/core';
import { Router } from '@angular/router';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App {
  protected readonly title = signal('query-generator-ui');

  constructor(private router: Router) { }

  goHome() {
    this.router.navigate(['/']);
  }

  goToGenerateEmbedding() {
    this.router.navigate(['/generate_embedding']);
  }

  goToGenerateQuery() {
    this.router.navigate(['/generate_query']);
  }
}
