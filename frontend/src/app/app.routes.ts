import { Routes } from '@angular/router';
import { Home } from './home/home';
import { ControlGeneratedQuery } from './control-generated-query/control-generated-query';
import { GenerateEmbedding } from './generate-embedding/generate-embedding';
import { GenerateQuery } from './generate-query/generate-query';
import { TranslateQuerySql } from './translate-query-sql/translate-query-sql';


export const routes: Routes = [
    { path: '', component: Home },
    { path: 'generate_embedding', component: GenerateEmbedding },
    { path: 'control_generated_query', component: ControlGeneratedQuery },
    { path: 'generate_query', component: GenerateQuery },
    { path: 'translate_query_sql', component: TranslateQuerySql },
];
