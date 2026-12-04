import unittest
from search import build, sources, search, chunks


class SearchTests(unittest.TestCase):
    def test_context_recovers_related_chunk_without_same_words(self):
        index=build(sources())
        lexical=search(index,'resgatar excluídos','lexical')
        semantic=search(index,'resgatar excluídos','semantic')
        self.assertFalse(any(r['source']=='backup.md' for r in lexical))
        self.assertTrue(any(r['source']=='backup.md' for r in semantic))
        self.assertTrue(all(semantic[i]['score']>=semantic[i+1]['score'] for i in range(len(semantic)-1)))
        self.assertEqual(search(index,'zqxwq inexistentezz'),[])

    def test_rebuild_changes_index_and_preserves_sources(self):
        before=build(sources())
        after=build(sources()+[{'id':'novo.txt','title':'Novo','text':'Inspeção preventiva verifica cabos elétricos e conectores.'}])
        self.assertNotEqual(before['source_sha256'],after['source_sha256'])
        self.assertEqual(search(after,'cabos conectores','lexical')[0]['source'],'novo.txt')
        self.assertEqual(len(chunks([{'id':'x','title':'Longo','text':' '.join(['palavra']*250)}])),3)
        with self.assertRaises(ValueError):
            search(after,'')
        with self.assertRaises(ValueError):
            build([{'id':'x','title':'Vazio','text':''}])


if __name__=='__main__':
    unittest.main()
