import { Component } from '@angular/core';
import { Router } from '@angular/router';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [],
  templateUrl: './home.html',
  styleUrl: './home.css'
})
export class Home {
  constructor(private router: Router) { }

  goToGenerateEmbedding() {
    this.router.navigate(['/generate_embedding']);
  }

  goToGenerateQuery() {
    this.router.navigate(['/generate_query']);
  }

  goToControlQuery() {
    this.router.navigate(['/control_generated_query']);
  }

  goToTranslateSQL() {
    this.router.navigate(['/translate_query_sql']);
  }
}
